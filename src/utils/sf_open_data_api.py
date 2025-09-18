import requests
# import json
# from pathlib import Path
from src.storage_manager import StorageManager

## TODO - figure out more formal way to do file storage. 
def download_dataset_from_api(dataset_id: str):
    
    # Resolve output directory inside the repo and ensure it exists
    # base_dir = Path(__file__).resolve().parents[2] / "data" / "sf_datasets"
    # outfile = base_dir / f"{dataset_id}.json"

    # Construct the SODA API URL
    url = f"https://data.sfgov.org/resource/{dataset_id}.json"

    # Parameters: limit rows, or page through with $offset
    params = {
        "$limit": 1000,   # number of rows per page (max ~50k depending on endpoint)
        "$offset": 0
    }

    rows = []
    for _ in range(10):  # TODO - think about better way of handling really large datasets
        r = requests.get(url, headers={}, params=params, timeout=60)
        r.raise_for_status()
        batch = r.json()
        if not batch:
            print('done')
            break
        rows.extend(batch)
        print(f"Fetched {len(batch)} rows, total {len(rows)}")
        params["$offset"] += params["$limit"]


    storage_manager = StorageManager()
    storage_manager.save_json(rows, dataset_id)

    # # Save to file
    # with open(outfile, "w", encoding="utf-8") as f:
    #     json.dump(rows, f, ensure_ascii=False, indent=2)
    
    return dataset_id
 