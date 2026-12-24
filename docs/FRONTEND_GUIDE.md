# Frontend guide

React 18, Vite, Redux Toolkit, React Router, Axios. You need to know basic
JavaScript; everything else is explained here.

## 1. Beginner

**Component:** a function that returns what should be visible. `Badge.jsx` is the
smallest one here: read it first.

**Props** are its inputs: `<Badge variant="blue">New</Badge>`.

**State** is what a component remembers. Changing it draws the component again:

```jsx
const [name, setName] = useState("");
<Input value={name} onChange={(e) => setName(e.target.value)} />
```

**Effect** (`useEffect`) runs something after drawing, for example loading data.

**Route:** `App.jsx` connects an address with a page. Clicking a `<Link>`
changes the page without reloading the site.

## 2. Intermediate

### Loading data

Almost every page looks like this:

```jsx
const { data, error, reload } = useAsync(() => catalog.course(slug), [slug]);
if (error) return <Alert variant="error">{error.message}</Alert>;
if (!data) return <Spinner label="Loading course…" />;
```

`useAsync` also ignores a late answer that belongs to the previous page.

### Calling the API

A page uses a function from `services/`, never Axios. `apiClient.js` adds the
token, renews it when it has expired, and turns each error into
`{status, code, message, details}`. `fieldErrorsFromApi()` puts the details next
to the right input.

### Three kinds of state

| Kind | Where | Example |
| ---- | ----- | ------- |
| One component | `useState` | Text in a form |
| The address | `useSearchParams` | `/courses?category=linux`: can be shared and reloaded |
| The whole app | Redux (`store/slices`) | Who is logged in, toasts, sidebar |

Data from the server is *not* kept in Redux; each page loads what it needs, so it is never out of date.

### Roles

`ProtectedRoute` shows a page only to the right role, and `navConfig.js` builds
the menu. Both are for comfort. The protection is in Flask.

### Styles

Plain CSS files next to their component, all class names start with `ca-`.
Colours, spacing and sizes are variables from `styles/tokens.css`; never write
a colour directly.

## 3. Advanced

* **Code splitting:** pages load when they are opened (`lazy` in `App.jsx`). The terminal library is only downloaded for a lab.
* **One refresh for many requests:** ten requests that fail with an expired token share one refresh call (`refreshPromise` in `apiClient.js`). Without it, token rotation would log the user out.
* **Errors:** `ErrorBoundary` keeps the menu alive when a page crashes.
* **Focus:** after a page change, `RouteEffects.jsx` moves the focus to the new page; `Modal.jsx` keeps it inside the dialog.
* **XSS:** React escapes text. Lesson text goes through `Markdown.jsx`, which drops raw HTML. `dangerouslySetInnerHTML` is not used anywhere. The production build also has a Content Security Policy.
* **Settings:** Vite reads `.env` in the project root. Only names starting with `VITE_` reach the browser. Never give a secret such a name: everybody can read it.

## 4. Recipe: a new page

1. Copy a small page such as `pages/student/Announcements.jsx`.
2. Add a function in `services/`.
3. Handle loading, error, empty and data.
4. Use `PageHeader`; it creates the only `<h1>` and the title of the browser tab.
5. Add the route in `App.jsx` and the entry in `navConfig.js`.
6. Write a test: mock the service, render with `renderWithProviders`, check what a person sees.

Use real data or nothing. Invented numbers are not allowed; examples must be labelled.

## 5. Interview questions

1. *What does the dependency list of an effect do?* It says when to run again.
2. *Why is the access token not in localStorage?* Any injected script could read it and use it elsewhere.
3. *When do you need Redux?* When distant components share state that changes; not for every request.
4. *Why does a list need `key`?* So React can match old and new entries.

## 6. Exercises

1. Beginner: add a new `variant` to `Badge` and use it on one page.
2. Intermediate: add the sort order of the course catalogue to the address.
3. Advanced: remove the shared `refreshPromise`, let the token expire (see [AUTHENTICATION_AND_RBAC](AUTHENTICATION_AND_RBAC.md) section 5) and watch the network tab. Put it back.
