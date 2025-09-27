import React from 'react';
import CollapsibleToolWrapper from '../shared/CollapsibleToolWrapper';
import DownloadDatasetResult from '../tools/DownloadDatasetResult';
import SearchDatasetResult from '../tools/SearchDatasetResult';
import QueryDatabaseResult from '../tools/QueryDatabaseResult';
import GenericToolResult from '../tools/GenericToolResult';

const ToolResult = ({ content, toolName }) => {
  
  const getTitle = () => {
    switch (toolName?.toLowerCase()) {
      case 'download_dataset':
        // Try to extract dataset info for title
        try {
          const parsed = typeof content === 'string' ? JSON.parse(content) : content;
          const datasetName = parsed?.dataset_name || 'Dataset';
          const rowCount = parsed?.n_rows;
          return `${datasetName}${rowCount ? ` (${rowCount} rows)` : ''}`;
        } catch {
          return 'Dataset Download Result';
        }
      
      case 'search_datasets':
        // Try to extract dataset count and names for title
        try {
          const parsed = typeof content === 'string' ? JSON.parse(content) : content;
          const datasets = parsed?.datasets || [];
          const count = datasets.length;
          const previewNames = datasets.slice(0, 2).map(d => d.title || d.name).filter(Boolean);
          const namePreview = previewNames.length > 0 ? ` - ${previewNames.join(', ')}${count > 2 ? '...' : ''}` : '';
          return `Found ${count} dataset${count !== 1 ? 's' : ''}${namePreview}`;
        } catch {
          return 'Dataset Search Results';
        }
      
      case 'query_session_database':
        // Try to extract result count and column info for title
        try {
          if (typeof content === 'string') {
            if (content.trim().startsWith('{')) {
              const parsed = JSON.parse(content);
              const rowCount = parsed.row_count;
              const columns = parsed.columns || [];
              const columnPreview = columns.length > 0 ? ` - Columns: ${columns.slice(0, 3).join(', ')}${columns.length > 3 ? '...' : ''}` : '';
              return `Query Results${rowCount !== null && rowCount !== undefined ? ` (${rowCount} rows)` : ''}${columnPreview}`;
            } else if (content.trim().startsWith('[')) {
              const parsed = JSON.parse(content);
              const rowCount = Array.isArray(parsed) ? parsed.length : null;
              const columns = parsed.length > 0 ? Object.keys(parsed[0]) : [];
              const columnPreview = columns.length > 0 ? ` - Columns: ${columns.slice(0, 3).join(', ')}${columns.length > 3 ? '...' : ''}` : '';
              return `Query Results${rowCount !== null ? ` (${rowCount} rows)` : ''}${columnPreview}`;
            }
          }
          return 'Query Results';
        } catch {
          return 'Query Results';
        }
      
      default:
        return toolName ? `${toolName}` : 'Tool Result';
    }
  };

  const renderToolComponent = () => {
    // Route to appropriate tool-specific component based on tool name
    switch (toolName?.toLowerCase()) {
      case 'download_dataset':
        return <DownloadDatasetResult content={content} toolName={toolName} />;
      
      case 'search_datasets':
        return <SearchDatasetResult content={content} toolName={toolName} />;
      
      case 'query_session_database':
        return <QueryDatabaseResult content={content} toolName={toolName} />;
      
      default:
        return <GenericToolResult content={content} toolName={toolName} />;
    }
  };

  return (
    <CollapsibleToolWrapper 
      title={getTitle()}
      type="result"
    >
      {renderToolComponent()}
    </CollapsibleToolWrapper>
  );
};

export default ToolResult;