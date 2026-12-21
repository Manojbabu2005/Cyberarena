/**
 * FILE: src/pages/admin/UserManagement.jsx
 *
 * PURPOSE:
 *   Admin screen backed by the real API (/api/v1/admin/users):
 *   search + filter + paginate users, open a user to see account history,
 *   change roles, activate / deactivate.
 *
 * DATA FLOW:
 *   filters state -> adminService.listUsers(params) -> table rows
 *   "Manage" -> adminService.getUser(id) -> modal with roles + history
 *   Save roles / toggle status -> PUT/PATCH -> refresh list + toast
 *
 * BUSINESS RULES SHOWN TO THE ADMIN (enforced by the backend):
 *   cannot demote/deactivate yourself, the last admin is protected,
 *   every user keeps at least one role.
 */
import { useCallback, useEffect, useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { Search } from "lucide-react";

import { PageHeader } from "../../components/PageHeader";
import { Alert, Badge, Button, Card, CardContent, Input, Modal, Select, Spinner, Table } from "../../components/ui";
import { adminService } from "../../services/adminService";
import { pushToast } from "../../store/slices/uiSlice";
import "./UserManagement.css";

const ROLES = ["student", "instructor", "admin"];
const formatDate = (iso) => (iso ? new Date(iso).toLocaleString() : "—");

export function UserManagement() {
  const dispatch = useDispatch();
  const me = useSelector((state) => state.auth.user);
  const [filters, setFilters] = useState({ search: "", role: "", status: "", page: 1 });
  const [result, setResult] = useState({ items: [], pagination: null });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selected, setSelected] = useState(null); // { user, history }
  const [draftRoles, setDraftRoles] = useState([]);
  const [saving, setSaving] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const params = { page: filters.page, per_page: 20 };
      if (filters.search.trim()) params.search = filters.search.trim();
      if (filters.role) params.role = filters.role;
      if (filters.status) params.status = filters.status;
      setResult(await adminService.listUsers(params));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [filters]);

  useEffect(() => {
    const timer = setTimeout(load, 250); // debounce typing in the search box
    return () => clearTimeout(timer);
  }, [load]);

  const setFilter = (field) => (e) => setFilters((f) => ({ ...f, [field]: e.target.value, page: 1 }));

  const openUser = async (id) => {
    try {
      const detail = await adminService.getUser(id);
      setSelected(detail);
      setDraftRoles(detail.user.roles);
    } catch (err) {
      dispatch(pushToast({ title: "Could not load user", message: err.message, variant: "error" }));
    }
  };

  const toggleRole = (role) =>
    setDraftRoles((roles) => (roles.includes(role) ? roles.filter((r) => r !== role) : [...roles, role]));

  const run = async (action, successTitle) => {
    setSaving(true);
    try {
      await action();
      dispatch(pushToast({ title: successTitle, variant: "success" }));
      await openUser(selected.user.id);
      await load();
    } catch (err) {
      dispatch(pushToast({ title: "Action failed", message: err.message, variant: "error" }));
    } finally {
      setSaving(false);
    }
  };

  const columns = [
    { key: "full_name", header: "Name" },
    { key: "email", header: "Email" },
    {
      key: "roles",
      header: "Roles",
      render: (u) => (
        <span className="ca-users__roles">
          {u.roles.map((r) => (
            <Badge key={r} variant={r === "admin" ? "danger" : r === "instructor" ? "blue" : "neutral"}>{r}</Badge>
          ))}
        </span>
      ),
    },
    {
      key: "status",
      header: "Status",
      render: (u) => (
        <span className="ca-users__roles">
          <Badge variant={u.is_active ? "success" : "warning"} dot>{u.is_active ? "Active" : "Inactive"}</Badge>
          {!u.email_verified && <Badge variant="neutral">Unverified</Badge>}
        </span>
      ),
    },
    { key: "created_at", header: "Joined", render: (u) => formatDate(u.created_at) },
    {
      key: "actions",
      header: "",
      render: (u) => (
        <Button size="sm" variant="outline" onClick={() => openUser(u.id)}>
          Manage
        </Button>
      ),
    },
  ];

  const pagination = result.pagination;
  const isSelf = selected && me && selected.user.id === me.id;

  return (
    <div className="ca-users">
      <PageHeader eyebrow="Admin" title="User Management" description="Search accounts, assign roles and control access." />

      <Card>
        <CardContent>
          <div className="ca-users__filters">
            <label className="ca-users__search">
              <Search size={16} aria-hidden="true" />
              <Input placeholder="Search name or email" value={filters.search} onChange={setFilter("search")} aria-label="Search users" />
            </label>
            <Select value={filters.role} onChange={setFilter("role")} aria-label="Filter by role">
              <option value="">All roles</option>
              {ROLES.map((r) => <option key={r} value={r}>{r}</option>)}
            </Select>
            <Select value={filters.status} onChange={setFilter("status")} aria-label="Filter by status">
              <option value="">Any status</option>
              <option value="active">Active</option>
              <option value="inactive">Inactive</option>
            </Select>
          </div>

          {error && <Alert variant="error">{error}</Alert>}
          {loading ? <Spinner label="Loading users…" /> : <Table columns={columns} rows={result.items} emptyMessage="No users match these filters." />}

          {pagination && pagination.pages > 1 && (
            <div className="ca-users__pager">
              <Button size="sm" variant="outline" disabled={filters.page <= 1}
                onClick={() => setFilters((f) => ({ ...f, page: f.page - 1 }))}>Previous</Button>
              <span>Page {pagination.page} of {pagination.pages} · {pagination.total} users</span>
              <Button size="sm" variant="outline" disabled={filters.page >= pagination.pages}
                onClick={() => setFilters((f) => ({ ...f, page: f.page + 1 }))}>Next</Button>
            </div>
          )}
        </CardContent>
      </Card>

      <Modal
        open={!!selected}
        onClose={() => setSelected(null)}
        title={selected ? selected.user.full_name : ""}
        footer={
          selected && (
            <>
              <Button
                variant={selected.user.is_active ? "danger" : "secondary"}
                disabled={saving || isSelf}
                onClick={() => run(() => adminService.setActive(selected.user.id, !selected.user.is_active),
                  selected.user.is_active ? "Account deactivated" : "Account activated")}
              >
                {selected.user.is_active ? "Deactivate" : "Activate"}
              </Button>
              <Button
                disabled={saving || draftRoles.length === 0}
                onClick={() => run(() => adminService.setRoles(selected.user.id, draftRoles), "Roles updated")}
              >
                Save roles
              </Button>
            </>
          )
        }
      >
        {selected && (
          <div className="ca-users__detail">
            <p className="ca-users__meta">{selected.user.email} · last login {formatDate(selected.user.last_login_at)}</p>
            {isSelf && <Alert variant="info">You cannot remove your own admin role or deactivate yourself.</Alert>}
            <fieldset className="ca-users__role-set">
              <legend>Roles</legend>
              {ROLES.map((role) => (
                <label key={role}>
                  <input type="checkbox" checked={draftRoles.includes(role)} onChange={() => toggleRole(role)} /> {role}
                </label>
              ))}
            </fieldset>
            <h3 className="ca-users__history-title">Account history</h3>
            {selected.history.length === 0 ? (
              <p className="ca-users__meta">No recorded activity.</p>
            ) : (
              <ul className="ca-users__history">
                {selected.history.map((h) => (
                  <li key={h.id}>
                    <code>{h.action}</code> <span>{formatDate(h.created_at)}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}
      </Modal>
    </div>
  );
}
