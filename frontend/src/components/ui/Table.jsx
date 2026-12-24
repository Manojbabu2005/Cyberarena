/**
 * FILE: src/components/ui/Table.jsx
 * PURPOSE: Table from `columns` [{key, header, render?}] and `rows`. It scrolls sideways on
 * small screens and can be focused, so keyboard users can scroll it too.
 * USED BY: every page, through components/ui/index.js.
 */
import "./Table.css";

export function Table({ columns, rows, emptyMessage = "No records available yet." }) {
  return (
    <div className="ca-table-wrap" role="group" aria-label="Table" tabIndex={0}>
      <table className="ca-table">
        <thead>
          <tr>
            {columns.map((col) => (
              <th key={col.key}>{col.header || <span className="ca-sr-only">Actions</span>}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.length === 0 ? (
            <tr>
              <td colSpan={columns.length} className="ca-table__empty">
                {emptyMessage}
              </td>
            </tr>
          ) : (
            rows.map((row, idx) => (
              <tr key={row.id ?? idx}>
                {columns.map((col) => (
                  <td key={col.key}>
                    {col.render ? col.render(row) : row[col.key]}
                  </td>
                ))}
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  );
}
