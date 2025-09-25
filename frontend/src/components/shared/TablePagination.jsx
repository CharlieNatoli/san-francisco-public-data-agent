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
    <div className="pagination">
      <div className="pagination__info">
        Showing {startRow}-{endRow} of {totalCount} rows
      </div>
      <div className="pagination__controls">
        <button
          onClick={onPreviousPage}
          disabled={currentPage === 0}
          className="pagination__button"
        >
          Previous
        </button>
        <span className="pagination__page-info">
          Page {currentPage + 1} of {totalPages}
        </span>
        <button
          onClick={onNextPage}
          disabled={!hasMore}
          className="pagination__button"
        >
          Next
        </button>
      </div>
    </div>
  );
};

export default React.memo(TablePagination);