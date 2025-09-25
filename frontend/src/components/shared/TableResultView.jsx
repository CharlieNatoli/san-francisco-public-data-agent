import React from 'react';
import { useTableData } from '../../hooks/useTableData';
import TableView from './TableView';
import TablePagination from './TablePagination';
import RateLimitError from './RateLimitError';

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
        <div className="message-header message-header--neutral">
          <span>{icon}</span>
          {title}
        </div>
        <div className="state-container">
          Loading data...
        </div>
      </div>
    );
  }

  if (error) {
    // Handle rate limit errors specially
    if (error.isRateLimit) {
      return <RateLimitError rateLimitData={error.rateLimitData} />;
    }
    
    return (
      <div className="message-element tool-result">
        <div className="message-header message-header--error">
          <span>❌</span>
          Error Loading Data
        </div>
        <div className="message-content message-content--error">
          {error.message || error}
        </div>
      </div>
    );
  }

  if (data.length === 0) {
    return (
      <div className="message-element tool-result">
        <div className="message-header message-header--neutral">
          <span>{icon}</span>
          {title}
        </div>
        <div className="state-container">
          No data found.
        </div>
      </div>
    );
  }

  return (
    <div className="message-element tool-result">
      <div className="message-header message-header--success">
        <span>{icon}</span>
        {title} ({totalCount} total rows)
      </div>
      
      <div className="table-container">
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