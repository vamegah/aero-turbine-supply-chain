import glob

for f in glob.glob("test_*.py"):
    with open(f, "r", encoding="utf-8") as fh:
        first = fh.readline().rstrip("\n")
    print(f, repr(first))
