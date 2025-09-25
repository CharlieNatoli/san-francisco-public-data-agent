/**
 * Parses query result content and extracts structured data
 * @param {string} content - Raw content from the query result
 * @returns {Object} Parsed result with type, data, and metadata
 */
export const parseQueryResult = (content) => {
  if (typeof content !== 'string') {
    return {
      type: 'raw',
      content: String(content),
      isError: false,
      resultCount: null
    };
  }

  try {
    // Try to parse as JSON for new format
    if (content.trim().startsWith('{')) {
      const parsed = JSON.parse(content);
      if (parsed.toolDisplayQuery) {
        return {
          type: 'table',
          toolDisplayQuery: parsed.toolDisplayQuery,
          resultCount: parsed.row_count,
          isError: false
        };
      }
    }
    
    // Check for error conditions
    const isError = content.toLowerCase().includes('error') || 
                   content.toLowerCase().includes('failed');
    
    // Try to parse as JSON array (old format)
    if (content.trim().startsWith('[')) {
      const parsed = JSON.parse(content);
      if (Array.isArray(parsed)) {
        const resultCount = parsed.length;
        const displayContent = parsed.length === 0 ? 
          "No results found." : 
          JSON.stringify(parsed, null, 2);
        
        return {
          type: 'formatted',
          content: displayContent,
          isError,
          resultCount
        };
      }
    }
    
    // Default case - return as is
    return {
      type: 'raw',
      content,
      isError,
      resultCount: null
    };
    
  } catch (error) {
    return {
      type: 'raw',
      content,
      isError: true,
      resultCount: null
    };
  }
};