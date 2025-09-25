import React from 'react';

const TablePagination = ({ 
  currentPage, 
  totalPages, 
  startRow, 
  endRow, 
  totalCount, 
  hasMore, 
  onPreviousPage, 
  onNextPage 
}) => {
  if (totalPages <= 1) {
    return null;
  }

  return (
    <div style={{
      padding: '12px 16px',
      backgroundColor: '#f6f8fa',
      borderTop: '1px solid #e1e4e8',
      display: 'flex',
      justifyContent: 'space-between',
      alignItems: 'center',
      fontSize: '11px'
    }}>
      <div style={{ color: '#586069' }}>
        Showing {startRow}-{endRow} of {totalCount} rows
      </div>
      <div style={{ display: 'flex', gap: '8px' }}>
        <button
          onClick={onPreviousPage}
          disabled={currentPage === 0}
          style={{
            padding: '6px 12px',
            border: '1px solid #e1e4e8',
            borderRadius: '4px',
            backgroundColor: currentPage === 0 ? '#f6f8fa' : '#fff',
            color: currentPage === 0 ? '#6a737d' : '#24292e',
            cursor: currentPage === 0 ? 'not-allowed' : 'pointer',
            fontSize: '11px'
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
          onClick={onNextPage}
          disabled={!hasMore}
          style={{
            padding: '6px 12px',
            border: '1px solid #e1e4e8',
            borderRadius: '4px',
            backgroundColor: !hasMore ? '#f6f8fa' : '#fff',
            color: !hasMore ? '#6a737d' : '#24292e',
            cursor: !hasMore ? 'not-allowed' : 'pointer',
            fontSize: '11px'
          }}
        >
          Next
        </button>
      </div>
    </div>
  );
};

export default React.memo(TablePagination);