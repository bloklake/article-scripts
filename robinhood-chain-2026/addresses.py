"""Where did Robinhood Chain's daily addresses go in December 2026?

1. Downloads sender, destination, type and value of every transaction on seven days (Dec 16-20, 23 and 30).
2. Finds the ten destinations with the most senders on Dec 16 that received nothing on Dec 30.
3. Follows the addresses that used only those ten on Dec 16: did they send their ether away, and were they seen again?
4. Checks a random sample of 1,000 of them on a public node: ether left, and transactions sent in total.

Block marker transactions (type 106) and deposits from Ethereum (type 100) are left out."""
import json, os, random, threading, time
from concurrent.futures import ThreadPoolExecutor
import duckdb, pyarrow as pa, pyarrow.parquet as pq, requests
import bl

RPC = os.environ.get("RH_RPC", "https://rpc.mainnet.chain.robinhood.com")
# First block of each UTC day, from block timestamps
DAYS = json.load(open("days.json"))
PULL = ["2026-12-16", "2026-12-17", "2026-12-18", "2026-12-19", "2026-12-20", "2026-12-23", "2026-12-30"]
STEP = 60_000


# Amounts and function names are only needed on the days the ether moved
MOVED = ("2026-12-17", "2026-12-18", "2026-12-19", "2026-12-20")


def pull(job):
    a, b, fields = job
    return list(bl.query_transactions(a, b, fields))


os.makedirs("data", exist_ok=True)
with ThreadPoolExecutor(4) as ex:
    for d in PULL:
        path = f"data/{d}.parquet"
        if os.path.exists(path):
            continue
        a, b = DAYS[d]
        fields = ["from", "to", "type"] + (["value", "sighash"] if d in MOVED else [])
        parts = ex.map(pull, [(x, min(x + STEP - 1, b), fields) for x in range(a, b + 1, STEP)])
        pq.write_table(pa.concat_tables([t for p in parts for t in p]), path + ".tmp", compression="zstd")
        os.replace(path + ".tmp", path)
        print(f"# {d}: {bl.BYTES / 1e6:,.0f} MB downloaded so far", flush=True)

q = duckdb.connect()
q.execute("set memory_limit='8GB'; set temp_directory='data/tmp'")
one = lambda s: q.execute(s).fetchall()[0][0]
q.execute("""create table t as select regexp_extract(filename,'(2026-..-..)',1) d, "from" f, "to" o, value v, sighash sg
  from read_parquet('data/2026-*.parquet', filename=true, union_by_name=true) where type not in (100, 106)""")

print("Senders per day")
for d, n, one_tx in q.execute("""select d, count(*), count(*) filter(n=1) from (select d, f, count(*) n from t group by 1,2)
  group by 1 order by 1""").fetchall():
    print(f"  {d}: {n:,} ({one_tx:,} sent one transaction)")

q.execute("""create table top as select o, count(distinct f) filter(d='2026-12-16') n from t where o is not null group by 1
  having count(*) filter(d='2026-12-30')=0 order by n desc limit 10""")
q.execute("""create table grp as select f, any_value(o) o from t where d='2026-12-16' group by 1
  having bool_and(coalesce(o in (select o from top), false))""")
n = one("select count(*) from grp")
print(f"\nAddresses that used only the ten destinations on Dec 16: {n:,} of {one('''select count(distinct f) from t where d='2026-12-16' '''):,}")

# A plain ether transfer: no function called, value above zero
q.execute("""create table sweep as select t.d, t.o, t.f, grp.o src from t join grp using(f)
  where t.d between '2026-12-17' and '2026-12-20' and t.sg is null and ltrim(hex(t.v),'0')<>''""")
s = one("select count(distinct f) from sweep")
print(f"  sent ether in a plain transfer, Dec 17-20: {s:,} ({s / n:.1%})")
print(f"  active on Dec 23 or Dec 30: {one('''select count(distinct f) from t join grp using(f) where d>='2026-12-23' '''):,}")

print("\nBy destination: addresses, sent ether away, most of them to one wallet")
for o, a, b, c in q.execute("""with x as (select src, o, count(distinct f) n from sweep group by 1,2)
  select grp.o, count(distinct grp.f) a, count(distinct sweep.f), coalesce((select max(n) from x where src=grp.o),0)
  from grp left join sweep on sweep.f=grp.f group by 1 order by a desc""").fetchall():
    print(f"  0x{o.hex()}: {a:,} / {b:,} / {c:,}")

print("\nDec 18: wallets receiving plain ether transfers from the most senders")
for o, a, v in q.execute("""select o, count(distinct f) a, sum(('0x'||hex(v))::uhugeint::double)/1e18 from t
  where d='2026-12-18' and sg is null and ltrim(hex(v),'0')<>'' group by 1 order by a desc limit 3""").fetchall():
    print(f"  0x{o.hex()}: {a:,} senders, {v:,.1f} ETH")

# What is left in a sample of the addresses
fs = [r[0] for r in q.execute("select f from grp order by f").fetchall()]
random.seed(1)
sample = ["0x" + f.hex() for f in random.sample(fs, 1000)]


def rpc(batch):
    for t in range(8):
        try:
            r = requests.post(RPC, json=batch, timeout=30).json()
            if isinstance(r, list) and len(r) == len(batch) and all("result" in x for x in r):
                return {x["id"]: int(x["result"], 16) for x in r}
        except (requests.RequestException, ValueError):
            pass
        time.sleep(1 + t)
    raise RuntimeError("the public node refused; rerun, or set RH_RPC to your own")


def read(method):
    out = {}
    for i in range(0, len(sample), 20):
        out |= rpc([{"jsonrpc": "2.0", "id": i + j, "method": method, "params": [a, "latest"]} for j, a in enumerate(sample[i:i + 20])])
    return sorted(out.values())


bal = read("eth_getBalance")
print(f"\nSample of 1,000, now: median ether left {bal[500] / 1e18:.9f}, 95th percentile {bal[950] / 1e18:.9f}, "
      f"holding over 0.0001 ETH: {sum(b > 1e14 for b in bal)}")
