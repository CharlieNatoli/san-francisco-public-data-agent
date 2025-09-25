import { useState, useEffect, useCallback } from 'react';
import { useChatContext } from '../context/ChatContext';
import { TABLE_CONSTANTS } from '../constants/table';

export const useTableData = (toolDisplayQuery) => {
  const { threadId } = useChatContext();
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [currentPage, setCurrentPage] = useState(0);
  const [totalCount, setTotalCount] = useState(0);
  const [hasMore, setHasMore] = useState(false);

  const fetchData = useCallback(async (offset = 0) => {
    if (!toolDisplayQuery || !threadId) {
      const missingItem = !toolDisplayQuery ? "Missing query" : "Missing thread ID";
      setError(missingItem);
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
          limit: TABLE_CONSTANTS.ROWS_PER_PAGE
        })
      });

      if (!response.ok) {
        if (response.status === 429) {
          // Rate limit exceeded - parse the response for details
          try {
            const rateLimitInfo = await response.json();
            console.log('🚦 Query DB received rateLimitInfo:', rateLimitInfo);
            const rateLimitError = new Error('Rate limit exceeded');
            rateLimitError.isRateLimit = true;
            rateLimitError.rateLimitData = rateLimitInfo.detail;
            setError(rateLimitError);
            setData([]);
            return;
          } catch (parseError) {
            console.log('🚦 Failed to parse query rate limit response:', parseError);
            setError('Rate limit exceeded for database queries');
            setData([]);
            return;
          }
        }
        throw new Error(`HTTP error! status: ${response.status}`);
      }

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
      if (err.isRateLimit) {
        setError(err);
      } else {
        setError(`Network error: ${err.message}`);
      }
      setData([]);
    } finally {
      setLoading(false);
    }
  }, [toolDisplayQuery, threadId]);

  useEffect(() => {
    fetchData(currentPage * TABLE_CONSTANTS.ROWS_PER_PAGE);
  }, [fetchData, currentPage]);

  const handlePreviousPage = useCallback(() => {
    if (currentPage > 0) {
      setCurrentPage(currentPage - 1);
    }
  }, [currentPage]);

  const handleNextPage = useCallback(() => {
    if (hasMore) {
      setCurrentPage(currentPage + 1);
    }
  }, [hasMore, currentPage]);

  const totalPages = Math.ceil(totalCount / TABLE_CONSTANTS.ROWS_PER_PAGE);
  const startRow = currentPage * TABLE_CONSTANTS.ROWS_PER_PAGE + 1;
  const endRow = Math.min(startRow + data.length - 1, totalCount);

  return {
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
  };
};