import requests
from src.utils.logger import log
from concurrent.futures import ThreadPoolExecutor, as_completed
import time
# from src.storage_manager import StorageManager

def download_dataset_from_api(dataset_id: str, verbose: bool = True):
    
    # Construct the SODA API URL
    url = f"https://data.sfgov.org/resource/{dataset_id}.json"

    log(f"📊 Downloading dataset {dataset_id} from {url}", verbose)

    # Parameters: limit rows, or page through with $offset
    MAX_ROWS = 75000  # Maximum rows we'll download
    BATCH_SIZE = 5000  # Rows per API call
    
    params = {
        "$limit": BATCH_SIZE,
        "$offset": 0
    }

    rows = []
    hit_max_limit = False
    
    # Calculate max iterations needed (75000 / 5000 = 15)
    max_iterations = (MAX_ROWS + BATCH_SIZE - 1) // BATCH_SIZE  # Ceiling division
    
    for _ in range(max_iterations):  
        # Check if we're about to exceed the limit
        if len(rows) >= MAX_ROWS:
            hit_max_limit = True
            break
            
        # Adjust batch size if we're close to the limit
        remaining = MAX_ROWS - len(rows)
        if remaining < BATCH_SIZE:
            params["$limit"] = remaining
            
        r = requests.get(url, headers={}, params=params, timeout=60) 
        r.raise_for_status()
        batch = r.json()
        
        if not batch:
            log('📊✅ Download complete', verbose)
            break
            
        rows.extend(batch)
        log(f"📊 Fetched {len(batch)} rows, total {len(rows)}", verbose)
        
        # Check if we hit the limit after adding this batch
        if len(rows) >= MAX_ROWS:
            hit_max_limit = True
            rows = rows[:MAX_ROWS]  # Ensure we don't exceed the limit
            log(f"⚠️ Hit maximum row limit of {MAX_ROWS:,} rows. Dataset may contain more rows.", verbose)
            break
            
        params["$offset"] += params["$limit"]

    # storage_manager = StorageManager()
    # storage_manager.save_json(rows, dataset_id)

    return dataset_id, rows, hit_max_limit


def download_single_batch(dataset_id: str, batch_num: int, batch_size: int = 5000, verbose: bool = True):
    """
    Download a single batch of data by batch number.
    
    Args:
        dataset_id: The ID of the dataset
        batch_num: Which batch to download (0-based)
        batch_size: Size of each batch
        verbose: Whether to log progress
    
    Returns:
        List of dicts representing the batch data (empty list if no data)
    """
    url = f"https://data.sfgov.org/resource/{dataset_id}.json"
    
    offset = batch_num * batch_size
    params = {
        "$limit": batch_size,
        "$offset": offset
    }
    
    try:
        r = requests.get(url, params=params, timeout=60)
        r.raise_for_status()
        batch = r.json()
        
        if batch and verbose:
            log(f"📊 Fetched batch {batch_num}: {len(batch)} rows from offset {offset}", verbose)
        
        return batch if batch else []
        
    except Exception as e:
        log(f"❌ Failed to fetch batch {batch_num}: {e}", verbose)
        return []


def get_dataset_row_count(dataset_id: str, verbose: bool = True):
    """
    Get the total row count of a dataset using SODA API.
    
    Args:
        dataset_id: The ID of the dataset
        verbose: Whether to log progress
    
    Returns:
        Total row count or None if error
    """
    url = f"https://data.sfgov.org/resource/{dataset_id}.json"
    params = {"$select": "count(*)"}
    
    try:
        r = requests.get(url, params=params, timeout=30)
        r.raise_for_status()
        result = r.json()
        
        # The response is a list with one dict containing the count
        if result and len(result) > 0 and 'count' in result[0]:
            count = int(result[0]['count'])
            log(f"📊 Dataset {dataset_id} has {count:,} total rows", verbose)
            return count
    except Exception as e:
        log(f"❌ Failed to get row count for {dataset_id}: {e}", verbose)
    
    return None


def download_dataset_parallel(dataset_id: str, verbose: bool = True, max_workers: int = 4):
    """
    Download dataset using parallel requests for faster performance.
    
    Args:
        dataset_id: The ID of the dataset
        verbose: Whether to log progress
        max_workers: Number of parallel workers (default 4)
    
    Returns:
        Tuple of (dataset_id, rows, hit_max_limit)
    """
    url = f"https://data.sfgov.org/resource/{dataset_id}.json"
    
    # First, get total row count to optimize pagination
    total_rows = get_dataset_row_count(dataset_id, verbose)
    
    MAX_ROWS = 75000
    BATCH_SIZE = 5000
    
    # Determine how many pages we need
    if total_rows:
        pages_needed = min((total_rows + BATCH_SIZE - 1) // BATCH_SIZE, 
                          (MAX_ROWS + BATCH_SIZE - 1) // BATCH_SIZE)
        hit_max_limit = total_rows > MAX_ROWS
        log(f"📊 Downloading {min(total_rows, MAX_ROWS):,} of {total_rows:,} rows using {max_workers} parallel workers", verbose)
    else:
        pages_needed = (MAX_ROWS + BATCH_SIZE - 1) // BATCH_SIZE
        hit_max_limit = False
        log(f"📊 Downloading dataset {dataset_id} using {max_workers} parallel workers", verbose)
    
    def fetch_page(page_num):
        """Fetch a single page of data."""
        offset = page_num * BATCH_SIZE
        limit = BATCH_SIZE
        
        # Adjust last page size if needed
        if offset + limit > MAX_ROWS:
            limit = MAX_ROWS - offset
            
        params = {
            "$limit": limit,
            "$offset": offset
        }
        
        try:
            r = requests.get(url, params=params, timeout=60)
            r.raise_for_status()
            batch = r.json()
            
            if batch:
                log(f"📊 Worker fetched {len(batch)} rows from offset {offset}", verbose)
            return page_num, batch
        except Exception as e:
            log(f"❌ Failed to fetch page {page_num}: {e}", verbose)
            return page_num, []
    
    # Download pages in parallel
    all_rows = [[] for _ in range(pages_needed)]
    
    start_time = time.time()
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        # Submit all download tasks
        future_to_page = {executor.submit(fetch_page, i): i for i in range(pages_needed)}
        
        # Collect results as they complete
        for future in as_completed(future_to_page):
            page_num, batch = future.result()
            all_rows[page_num] = batch
            
            # Check if we should stop early
            if not batch and page_num < pages_needed - 1:
                pages_needed = page_num
                break
    
    # Flatten results maintaining order
    rows = []
    for batch in all_rows:
        rows.extend(batch)
        if len(rows) >= MAX_ROWS:
            rows = rows[:MAX_ROWS]
            break
    
    elapsed = time.time() - start_time
    log(f"📊✅ Downloaded {len(rows):,} rows in {elapsed:.1f} seconds", verbose)
    
    if hit_max_limit:
        log(f"⚠️ Hit maximum row limit of {MAX_ROWS:,} rows. Dataset contains {total_rows:,} total rows.", verbose)
    
    return dataset_id, rows, hit_max_limit
 