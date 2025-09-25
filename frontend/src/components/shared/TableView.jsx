import React from 'react';
import { TABLE_CONSTANTS } from '../../constants/table';

const TableView = ({ data }) => {
  if (!data || data.length === 0) {
    return null;
  }

  const columns = Object.keys(data[0]);
  const tableMinWidth = columns.length * TABLE_CONSTANTS.MIN_COL_WIDTH_PX;

  return (
    <div className="table-view">
      <table style={{ minWidth: `${tableMinWidth}px` }}>
        <thead className="table-header">
          <tr>
            {columns.map((column, index) => (
              <th 
                key={index} 
                className="table-cell table-cell--header"
                style={{
                  width: `${TABLE_CONSTANTS.MIN_COL_WIDTH_PX}px`,
                  minWidth: `${TABLE_CONSTANTS.MIN_COL_WIDTH_PX}px`
                }}
              >
                {column}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {data.map((row, rowIndex) => (
            <tr key={rowIndex}>
              {columns.map((column, colIndex) => (
                <td 
                  key={colIndex} 
                  className="table-cell"
                  style={{
                    width: `${TABLE_CONSTANTS.MIN_COL_WIDTH_PX}px`,
                    minWidth: `${TABLE_CONSTANTS.MIN_COL_WIDTH_PX}px`
                  }}
                >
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