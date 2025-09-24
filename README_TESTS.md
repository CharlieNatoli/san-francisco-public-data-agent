# AI Agent Tools - Test Suite

This directory contains unit tests for the AI agent tools used in the SF Open Data Analysis Bot.

## Test Coverage

### 🔍 `search_datasets` Tool (6 tests)
- **Success scenarios**: OpenAI re-ranking with valid responses
- **Fallback behavior**: When OpenAI fails, falls back to Pinecone scoring
- **Edge cases**: Empty search results, malformed responses, missing metadata
- **Error handling**: Pinecone API failures

### 📥 `download_dataset` Tool (7 tests) 
- **Success path**: API download → data processing → database storage
- **API failures**: HTTP errors, malformed data
- **Storage failures**: Database connection issues, missing thread_id
- **Data processing**: JSON flattening, date parsing, empty datasets

### 🗃️ `query_session_database` Tool (11 tests)
- **Query execution**: SELECT, WHERE, GROUP BY, aggregations
- **Error scenarios**: Invalid SQL, non-existent tables
- **Current limitations**: DDL statements (CREATE VIEW) fail with pd.read_sql_query
- **Edge cases**: Empty results, large result truncation, date handling

## Architecture

### Minimal Mocking Strategy
- **External services mocked**: HTTP requests (`requests.get`), Pinecone API (`get_pc`, `Index`, `inference.embed`)
- **Real components tested**: `TemporaryDatabaseHandler` (creates actual SQLite databases)
- **Fake data**: Realistic SF Open Data API responses and Pinecone search results

### Test Data
- **`conftest.py`**: Shared fixtures with realistic SF dataset metadata
- **Sample datasets**: Housing, Police, Restaurant data matching actual SF Open Data structure
- **Thread isolation**: Each test gets unique thread_id for database isolation

## Running Tests

```bash
# Run all tests
python run_tests.py

# Verbose output  
python run_tests.py -v

# Install test dependencies
pip install -r test-requirements.txt
```

## Test Philosophy

- **Focus on critical paths**: Real-world failure modes and business logic
- **Test current behavior**: Tests reflect actual implementation, including quirks
- **Minimal but meaningful**: 24 focused tests covering the most important scenarios
- **Integration-friendly**: Tests work with real databases and data processing

## Key Insights from Testing

1. **`download_dataset`**: Always defaults thread_id to "default", storage success doesn't affect `sql_ready`
2. **`search_datasets`**: Always calls OpenAI even with empty results, returns malformed responses as-is
3. **`query_session_database`**: Can't handle DDL statements due to `pd.read_sql_query` limitation
4. **Error handling**: Generally robust with appropriate fallbacks

The test suite validates the tools work as designed while documenting current behavior and limitations.