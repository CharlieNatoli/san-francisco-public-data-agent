import React from 'react';
import { TABLE_CONSTANTS } from '../../constants/table';

const TableView = ({ data }) => {
  if (!data || data.length === 0) {
    return null;
  }

  const columns = Object.keys(data[0]);
  const tableMinWidth = columns.length * TABLE_CONSTANTS.MIN_COL_WIDTH_PX;

  return (
    <div style={{ overflow: 'auto', maxHeight: `${TABLE_CONSTANTS.MAX_TABLE_HEIGHT}px` }}>
      <table style={{
        width: '100%',
        minWidth: `${tableMinWidth}px`,
        borderCollapse: 'collapse',
        tableLayout: 'fixed',
        fontSize: '11px'
      }}>
        <thead>
          <tr style={{ backgroundColor: '#f6f8fa' }}>
            {columns.map((column, index) => (
              <th key={index} style={{
                padding: '8px 12px',
                textAlign: 'left',
                borderBottom: '1px solid #e1e4e8',
                fontWeight: '600',
                color: '#24292e',
                position: 'sticky',
                top: 0,
                backgroundColor: '#f6f8fa',
                width: `${TABLE_CONSTANTS.MIN_COL_WIDTH_PX}px`,
                minWidth: `${TABLE_CONSTANTS.MIN_COL_WIDTH_PX}px`,
                whiteSpace: 'normal',
                wordWrap: 'break-word',
                hyphens: 'auto'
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
                  padding: '8px 12px',
                  color: '#24292e',
                  verticalAlign: 'top',
                  width: `${TABLE_CONSTANTS.MIN_COL_WIDTH_PX}px`,
                  minWidth: `${TABLE_CONSTANTS.MIN_COL_WIDTH_PX}px`,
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
  );
};

export default React.memo(TableView);