import React, { useState, useEffect } from 'react';
import { useChatContext } from '../../context/ChatContext';

const MIN_COL_WIDTH_PX = 160;

const TableResultView = ({ toolDisplayQuery, title = "Data Results", icon = "📊" }) => {
  const { threadId } = useChatContext();
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [currentPage, setCurrentPage] = useState(0);
  const [totalCount, setTotalCount] = useState(0);
  const [hasMore, setHasMore] = useState(false);
  
  const ROWS_PER_PAGE = 10;

  const fetchData = async (offset = 0) => {

    if (!toolDisplayQuery || !threadId) {
      // specify which is missing
      if (!toolDisplayQuery) {
        setError("Missing query");
      } else {
        setError("Missing thread ID");
      }
      setLoading(false);
      return;
    }

    setLoading(true);
    try {
      const API_BASE_URL = window._env_?.API_BASE_URL || 'http://localhost:8080';
      const response = await fetch(`${API_BASE_URL}/query_database`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          query: toolDisplayQuery,
          thread_id: threadId,
          offset: offset,
          limit: ROWS_PER_PAGE
        })
      });

      const result = await response.json();
      
      if (result.success) {
        setData(result.data);
        setTotalCount(result.total_count);
        setHasMore(result.has_more);
        setError(null);
      } else {
        setError(result.error || 'Failed to fetch data');
        setData([]);
      }
    } catch (err) {
      setError(`Network error: ${err.message}`);
      setData([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData(currentPage * ROWS_PER_PAGE);
  }, [toolDisplayQuery, threadId, currentPage]);

  const handlePreviousPage = () => {
    if (currentPage > 0) {
      setCurrentPage(currentPage - 1);
    }
  };

  const handleNextPage = () => {
    if (hasMore) {
      setCurrentPage(currentPage + 1);
    }
  };

  const totalPages = Math.ceil(totalCount / ROWS_PER_PAGE);
  const startRow = currentPage * ROWS_PER_PAGE + 1;
  const endRow = Math.min(startRow + data.length - 1, totalCount);

  if (loading) {
    return (
      <div className="message-element tool-result">
        <div style={{ 
          fontWeight: 'bold', 
          marginBottom: '12px', 
          color: '#666',
          display: 'flex',
          alignItems: 'center',
          gap: '8px'
        }}>
          <span>{icon}</span>
          {title}
        </div>
        <div style={{ padding: '20px', textAlign: 'center', color: '#666' }}>
          Loading data...
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="message-element tool-result">
        <div style={{ 
          fontWeight: 'bold', 
          marginBottom: '12px', 
          color: '#d73a49',
          display: 'flex',
          alignItems: 'center',
          gap: '8px'
        }}>
          <span>❌</span>
          Error Loading Data
        </div>
        <div style={{
          backgroundColor: '#fdf2f2',
          border: '1px solid #f5c6cb',
          borderRadius: '8px',
          padding: '16px',
          color: '#721c24'
        }}>
          {error}
        </div>
      </div>
    );
  }

  if (data.length === 0) {
    return (
      <div className="message-element tool-result">
        <div style={{ 
          fontWeight: 'bold', 
          marginBottom: '12px', 
          color: '#666',
          display: 'flex',
          alignItems: 'center',
          gap: '8px'
        }}>
          <span>{icon}</span>
          {title}
        </div>
        <div style={{ padding: '20px', textAlign: 'center', color: '#666' }}>
          No data found.
        </div>
      </div>
    );
  }

  // Get columns from the first row
  const columns = Object.keys(data[0]);
  const tableMinWidth = columns.length * MIN_COL_WIDTH_PX;

  return (
    <div className="message-element tool-result">
      <div style={{ 
        fontWeight: 'bold', 
        marginBottom: '12px', 
        color: '#28a745',
        display: 'flex',
        alignItems: 'center',
        gap: '8px'
      }}>
        <span>{icon}</span>
        {title} ({totalCount} total rows)
      </div>
      
      {/* Table */}
      <div style={{
        border: '1px solid #e1e4e8',
        borderRadius: '8px',
        overflow: 'hidden',
        backgroundColor: '#fff'
      }}>
        <div style={{ overflow: 'auto', maxHeight: '400px' }}>
          <table style={{
            width: '100%',
            minWidth: `${tableMinWidth}px`,
            borderCollapse: 'collapse',
            tableLayout: 'fixed',
            fontSize: '13px'
          }}>
            <thead>
              <tr style={{ backgroundColor: '#f6f8fa' }}>
                {columns.map((column, index) => (
                  <th key={index} style={{
                    padding: '12px 16px',
                    textAlign: 'left',
                    borderBottom: '1px solid #e1e4e8',
                    fontWeight: '600',
                    color: '#24292e',
                    position: 'sticky',
                    top: 0,
                    backgroundColor: '#f6f8fa',
                    width: `${MIN_COL_WIDTH_PX}px`,
                    minWidth: `${MIN_COL_WIDTH_PX}px`,
                    whiteSpace: 'nowrap',
                    overflow: 'hidden',
                    textOverflow: 'ellipsis'
                  }}>
                    {column}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.map((row, rowIndex) => (
                <tr key={rowIndex} style={{
                  borderBottom: rowIndex < data.length - 1 ? '1px solid #e1e4e8' : 'none'
                }}>
                  {columns.map((column, colIndex) => (
                    <td key={colIndex} style={{
                      padding: '12px 16px',
                      color: '#24292e',
                      verticalAlign: 'top',
                      width: `${MIN_COL_WIDTH_PX}px`,
                      minWidth: `${MIN_COL_WIDTH_PX}px`,
                      overflow: 'hidden',
                      textOverflow: 'ellipsis',
                      whiteSpace: 'nowrap'
                    }}>
                      {row[column] !== null && row[column] !== undefined ? String(row[column]) : ''}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        
        {/* Pagination */}
        {totalPages > 1 && (
          <div style={{
            padding: '12px 16px',
            backgroundColor: '#f6f8fa',
            borderTop: '1px solid #e1e4e8',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            fontSize: '13px'
          }}>
            <div style={{ color: '#586069' }}>
              Showing {startRow}-{endRow} of {totalCount} rows
            </div>
            <div style={{ display: 'flex', gap: '8px' }}>
              <button
                onClick={handlePreviousPage}
                disabled={currentPage === 0}
                style={{
                  padding: '6px 12px',
                  border: '1px solid #e1e4e8',
                  borderRadius: '4px',
                  backgroundColor: currentPage === 0 ? '#f6f8fa' : '#fff',
                  color: currentPage === 0 ? '#6a737d' : '#24292e',
                  cursor: currentPage === 0 ? 'not-allowed' : 'pointer',
                  fontSize: '13px'
                }}
              >
                Previous
              </button>
              <span style={{ 
                padding: '6px 12px',
                color: '#586069'
              }}>
                Page {currentPage + 1} of {totalPages}
              </span>
              <button
                onClick={handleNextPage}
                disabled={!hasMore}
                style={{
                  padding: '6px 12px',
                  border: '1px solid #e1e4e8',
                  borderRadius: '4px',
                  backgroundColor: !hasMore ? '#f6f8fa' : '#fff',
                  color: !hasMore ? '#6a737d' : '#24292e',
                  cursor: !hasMore ? 'not-allowed' : 'pointer',
                  fontSize: '13px'
                }}
              >
                Next
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default TableResultView;