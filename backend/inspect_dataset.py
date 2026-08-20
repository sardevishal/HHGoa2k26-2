"""Quick dataset inspection"""
import sys
sys.path.insert(0, '.')
from datasets import load_dataset

print("Loading dataset sample...")
ds = load_dataset("ai4bharat/MSMARCO-XI", split="train", streaming=True, trust_remote_code=True)
for i, row in enumerate(ds):
    print(f"\n=== Row {i} ===")
    for k, v in row.items():
        val = str(v)[:120]
        print(f"  {k}: {val}")
    if i >= 2:
        break
print("\nDone!")
