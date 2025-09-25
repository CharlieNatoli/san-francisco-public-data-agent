import React from 'react';
import { useTableData } from '../../hooks/useTableData';
import TableView from './TableView';
import TablePagination from './TablePagination';

const TableResultView = ({ toolDisplayQuery, title = "Data Results", icon = "📊" }) => {
  const {
    data,
    loading,
    error,
    currentPage,
    totalCount,
    hasMore,
    totalPages,
    startRow,
    endRow,
    handlePreviousPage,
    handleNextPage
  } = useTableData(toolDisplayQuery);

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
      
      <div style={{
        border: '1px solid #e1e4e8',
        borderRadius: '8px',
        overflow: 'hidden',
        backgroundColor: '#fff'
      }}>
        <TableView data={data} />
        <TablePagination
          currentPage={currentPage}
          totalPages={totalPages}
          startRow={startRow}
          endRow={endRow}
          totalCount={totalCount}
          hasMore={hasMore}
          onPreviousPage={handlePreviousPage}
          onNextPage={handleNextPage}
        />
      </div>
    </div>
  );
};

export default React.memo(TableResultView);