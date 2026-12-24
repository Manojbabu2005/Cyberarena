/**
 * FILE: src/components/learning/CourseCatalog.jsx
 *
 * PURPOSE:
 *   Searchable, filterable, paginated course grid backed by
 *   GET /catalog/courses. Used by the public Courses page and the student
 *   Courses page (where cards link into the app instead of the public site).
 */
import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Search } from "lucide-react";

import { Alert, Button, EmptyState, Input, Select, Spinner } from "../ui";
import { CourseCard } from "./CourseCard";
import { DIFFICULTIES, catalog } from "../../services/learningService";
import { useAsync } from "../../hooks/useAsync";
import "./Learning.css";

export function CourseCatalog({ basePath = "/courses" }) {
  const [query] = useSearchParams(); // "/courses?category=linux" opens with that filter
  const [filters, setFilters] = useState({ search: "", category: query.get("category") || "", difficulty: "", sort: "newest", page: 1 });
  const [debounced, setDebounced] = useState(filters);
  const categories = useAsync(() => catalog.categories(), []);

  useEffect(() => {
    const t = setTimeout(() => setDebounced(filters), 250);
    return () => clearTimeout(t);
  }, [filters]);

  const { data, error, loading } = useAsync(() => {
    const params = { sort: debounced.sort, page: debounced.page, per_page: 12 };
    if (debounced.search.trim()) params.search = debounced.search.trim();
    if (debounced.category) params.category = debounced.category;
    if (debounced.difficulty) params.difficulty = debounced.difficulty;
    return catalog.courses(params);
  }, [debounced]);

  const set = (field) => (e) => setFilters((f) => ({ ...f, [field]: e.target.value, page: 1 }));
  const pagination = data?.pagination;

  return (
    <div className="ca-catalog-browser">
      <div className="ca-filters">
        <label className="ca-filters__search">
          <Search size={16} aria-hidden="true" />
          <Input placeholder="Search courses" value={filters.search} onChange={set("search")} aria-label="Search courses" />
        </label>
        <Select value={filters.category} onChange={set("category")} aria-label="Category">
          <option value="">All categories</option>
          {(categories.data || []).map((c) => <option key={c.slug} value={c.slug}>{c.name}</option>)}
        </Select>
        <Select value={filters.difficulty} onChange={set("difficulty")} aria-label="Difficulty">
          <option value="">Any difficulty</option>
          {DIFFICULTIES.map((d) => <option key={d} value={d}>{d}</option>)}
        </Select>
        <Select value={filters.sort} onChange={set("sort")} aria-label="Sort by">
          <option value="newest">Newest</option>
          <option value="title">Title</option>
          <option value="difficulty">Difficulty</option>
        </Select>
      </div>

      {error && <Alert variant="error" title="Could not load courses">{error.message}</Alert>}
      {loading && !data && <Spinner label="Loading courses…" />}
      {data && data.items.length === 0 && <EmptyState title="No courses found">Try a different search or filter.</EmptyState>}
      {data && data.items.length > 0 && (
        <div className="ca-catalog__grid">
          {data.items.map((course) => <CourseCard key={course.id} course={course} basePath={basePath} />)}
        </div>
      )}

      {pagination && pagination.pages > 1 && (
        <div className="ca-pager">
          <Button size="sm" variant="outline" disabled={filters.page <= 1} onClick={() => setFilters((f) => ({ ...f, page: f.page - 1 }))}>Previous</Button>
          <span>Page {pagination.page} of {pagination.pages}</span>
          <Button size="sm" variant="outline" disabled={filters.page >= pagination.pages} onClick={() => setFilters((f) => ({ ...f, page: f.page + 1 }))}>Next</Button>
        </div>
      )}
    </div>
  );
}
