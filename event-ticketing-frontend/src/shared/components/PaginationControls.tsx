import { ChevronLeft, ChevronRight } from 'lucide-react'
import './pagination.css'

export default function PaginationControls({
  total,
  page,
  pageSize,
  pageSizeOptions = [10, 25, 50],
  onPageChange,
  onPageSizeChange,
  showRange = true,
}: {
  total: number
  page: number
  pageSize: number
  pageSizeOptions?: number[]
  onPageChange: (page: number) => void
  onPageSizeChange: (pageSize: number) => void
  showRange?: boolean
}) {
  if (!total) return null

  const pageCount = Math.max(1, Math.ceil(total / pageSize))
  const currentPage = Math.min(Math.max(page, 1), pageCount)
  const firstItem = (currentPage - 1) * pageSize + 1
  const lastItem = Math.min(currentPage * pageSize, total)

  return (
    <nav className="pagination-controls" aria-label="Pagination">
      {showRange && <span className="pagination-range">Showing {firstItem}–{lastItem} of {total}</span>}
      <div className="pagination-actions">
        <label className="pagination-size">
          <span>Per page</span>
          <select aria-label="Items per page" value={pageSize} onChange={(event) => onPageSizeChange(Number(event.target.value))}>
            {pageSizeOptions.map((size) => <option key={size} value={size}>{size}</option>)}
          </select>
        </label>
        <button type="button" aria-label="Previous page" disabled={currentPage <= 1} onClick={() => onPageChange(currentPage - 1)}>
          <ChevronLeft size={16} />
        </button>
        <span className="pagination-page">Page {currentPage} of {pageCount}</span>
        <button type="button" aria-label="Next page" disabled={currentPage >= pageCount} onClick={() => onPageChange(currentPage + 1)}>
          <ChevronRight size={16} />
        </button>
      </div>
    </nav>
  )
}
