/**
 * FILE: src/pages/public/LearningPaths.jsx
 * PURPOSE: Learning-path catalogue (spec page 3) backed by GET /catalog/learning-paths,
 *          with search and difficulty/category filters. Shows progress when logged in.
 */
import { useEffect, useState } from "react";
import { Search } from "lucide-react";

import { PageHeader } from "../../components/PageHeader";
import { Alert, EmptyState, Input, Select, Spinner } from "../../components/ui";
import { PathCard } from "../../components/learning/PathCard";
import { DIFFICULTIES, catalog } from "../../services/learningService";
import { useAsync } from "../../hooks/useAsync";
import "./Catalog.css";
import "../../components/learning/Learning.css";

export function LearningPaths({ area = "public" }) {
  const [filters, setFilters] = useState({ search: "", difficulty: "", category: "" });
  const [debounced, setDebounced] = useState(filters);
  const categories = useAsync(() => catalog.categories(), []);
  useEffect(() => {
    const t = setTimeout(() => setDebounced(filters), 250);
    return () => clearTimeout(t);
  }, [filters]);
  const { data, error, loading } = useAsync(() => {
    const params = {};
    Object.entries(debounced).forEach(([k, v]) => v.trim() && (params[k] = v.trim()));
    return catalog.paths(params);
  }, [debounced]);
  const set = (field) => (e) => setFilters((f) => ({ ...f, [field]: e.target.value }));
  const basePath = area === "public" ? "/learning-paths" : "/app/student/learning-paths";

  return (
    <div className={`${area === "public" ? "ca-container " : ""}ca-page-stack ca-catalog`}>
      <PageHeader eyebrow="Learning paths" title="Structured learning paths" description="Sequenced tracks of courses that take you from fundamentals to specialised skills." />
      <div className="ca-filters">
        <label className="ca-filters__search">
          <Search size={16} aria-hidden="true" />
          <Input placeholder="Search learning paths" value={filters.search} onChange={set("search")} aria-label="Search learning paths" />
        </label>
        <Select value={filters.category} onChange={set("category")} aria-label="Category">
          <option value="">All categories</option>
          {(categories.data || []).map((c) => <option key={c.slug} value={c.slug}>{c.name}</option>)}
        </Select>
        <Select value={filters.difficulty} onChange={set("difficulty")} aria-label="Difficulty">
          <option value="">Any difficulty</option>
          {DIFFICULTIES.map((d) => <option key={d} value={d}>{d}</option>)}
        </Select>
      </div>
      {error && <Alert variant="error">{error.message}</Alert>}
      {loading && !data && <Spinner label="Loading learning paths…" />}
      {data && data.length === 0 && <EmptyState title="No learning paths found">Try a different search or filter.</EmptyState>}
      {data && data.length > 0 && (
        <div className="ca-catalog__grid">
          {data.map((p) => <PathCard key={p.id} path={p} basePath={basePath} />)}
        </div>
      )}
    </div>
  );
}
