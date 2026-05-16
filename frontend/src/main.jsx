import React, { useEffect, useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import "./styles.css";

const API_BASE = "http://localhost:8000/api";
const DEMO_CREDENTIALS = { username: "demo", password: "demo12345" };

function App() {
  const [token, setToken] = useState(() => localStorage.getItem("venuefinderToken") || "");
  const [activeView, setActiveView] = useState("venues");
  const [venues, setVenues] = useState([]);
  const [pagination, setPagination] = useState({ count: 0, next: null, previous: null });
  const [filters, setFilters] = useState({
    city: "",
    min_capacity: "",
    max_capacity: "",
    max_price: "",
  });
  const [venueLoading, setVenueLoading] = useState(false);
  const [venueError, setVenueError] = useState("");
  const [shortlist, setShortlist] = useState([]);
  const [shortlistLoading, setShortlistLoading] = useState(false);
  const [shortlistError, setShortlistError] = useState("");
  const [authError, setAuthError] = useState("");
  const [loginForm, setLoginForm] = useState(DEMO_CREDENTIALS);
  const [aiQuery, setAiQuery] = useState("");
  const [aiStatus, setAiStatus] = useState("idle");
  const [aiError, setAiError] = useState("");
  const [aiResults, setAiResults] = useState([]);

  const shortlistedIds = useMemo(
    () => new Set(shortlist.map((item) => item.venue.id)),
    [shortlist],
  );

  useEffect(() => {
    fetchVenues();
  }, []);

  useEffect(() => {
    if (token) {
      fetchShortlist(token);
    } else {
      setShortlist([]);
    }
  }, [token]);

  async function apiFetch(path, options = {}) {
    const headers = {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    };
    if (token) {
      headers.Authorization = `Token ${token}`;
    }

    const response = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers,
    });
    const text = await response.text();
    const data = text ? JSON.parse(text) : null;

    if (!response.ok) {
      const detail = data?.detail || Object.values(data || {})?.flat?.()?.[0];
      throw new Error(detail || "Something went wrong.");
    }
    return data;
  }

  async function login(event) {
    event.preventDefault();
    setAuthError("");
    try {
      const response = await fetch(`${API_BASE}/auth/token/`, {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: new URLSearchParams(loginForm),
      });
      const data = await response.json();
      if (!response.ok) {
        throw new Error("Could not log in with those credentials.");
      }
      localStorage.setItem("venuefinderToken", data.token);
      setToken(data.token);
    } catch (error) {
      setAuthError(error.message);
    }
  }

  function logout() {
    localStorage.removeItem("venuefinderToken");
    setToken("");
  }

  function buildVenueQuery(nextUrl) {
    if (nextUrl) {
      return nextUrl.replace(API_BASE, "").replace("http://localhost:8000/api", "");
    }
    const params = new URLSearchParams();
    Object.entries(filters).forEach(([key, value]) => {
      if (value !== "") {
        params.set(key, value);
      }
    });
    return `/venues/${params.toString() ? `?${params.toString()}` : ""}`;
  }

  async function fetchVenues(nextUrl = null) {
    setVenueLoading(true);
    setVenueError("");
    try {
      const data = await apiFetch(buildVenueQuery(nextUrl), {
        headers: token ? { Authorization: `Token ${token}` } : {},
      });
      setVenues(data.results || []);
      setPagination({
        count: data.count,
        next: data.next,
        previous: data.previous,
      });
    } catch (error) {
      setVenueError(error.message);
    } finally {
      setVenueLoading(false);
    }
  }

  async function fetchShortlist(authToken = token) {
    if (!authToken) {
      return;
    }
    setShortlistLoading(true);
    setShortlistError("");
    try {
      const response = await fetch(`${API_BASE}/shortlist/`, {
        headers: { Authorization: `Token ${authToken}` },
      });
      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || "Could not load shortlist.");
      }
      setShortlist(data.results || []);
    } catch (error) {
      setShortlistError(error.message);
    } finally {
      setShortlistLoading(false);
    }
  }

  async function toggleShortlist(venue) {
    if (!token) {
      setAuthError("Log in with the demo user before shortlisting venues.");
      return;
    }

    const isShortlisted = shortlistedIds.has(venue.id);
    try {
      await apiFetch(`/venues/${venue.id}/shortlist/`, {
        method: isShortlisted ? "DELETE" : "POST",
      });
      await fetchShortlist();
      await fetchVenues();
    } catch (error) {
      setShortlistError(error.message);
    }
  }

  async function startAiSearch(event) {
    event.preventDefault();
    if (!aiQuery.trim()) {
      setAiError("Enter a search query.");
      return;
    }

    setAiStatus("loading");
    setAiError("");
    setAiResults([]);

    try {
      const start = await apiFetch("/venues/search/", {
        method: "POST",
        body: JSON.stringify({ query: aiQuery.trim() }),
      });
      pollAiSearch(start.job_id);
    } catch (error) {
      setAiStatus("failed");
      setAiError(error.message);
    }
  }

  function pollAiSearch(jobId) {
    let attempts = 0;
    const interval = window.setInterval(async () => {
      attempts += 1;
      try {
        const data = await apiFetch(`/venues/search/${jobId}/`);
        if (data.status === "pending") {
          if (attempts >= 30) {
            window.clearInterval(interval);
            setAiStatus("failed");
            setAiError("AI search timed out. Please try again.");
          }
          return;
        }

        window.clearInterval(interval);
        if (data.status === "failed") {
          setAiStatus("failed");
          setAiError(data.error || "AI search failed. Please try again.");
          return;
        }

        setAiStatus("complete");
        setAiResults(data.results || []);
      } catch (error) {
        window.clearInterval(interval);
        setAiStatus("failed");
        setAiError(error.message);
      }
    }, 1500);
  }

  function updateFilter(name, value) {
    setFilters((current) => ({ ...current, [name]: value }));
  }

  return (
    <main className="min-h-screen bg-zinc-50 text-zinc-950">
      <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
        <header className="flex flex-col gap-4 border-b border-zinc-200 pb-5 md:flex-row md:items-end md:justify-between">
          <div>
            <h1 className="text-3xl font-semibold tracking-normal">Venuefinder</h1>
            <p className="mt-1 text-sm text-zinc-600">Search, shortlist, and compare event venues.</p>
          </div>
          <div className="w-full md:w-auto">
            {token ? (
              <div className="flex flex-wrap items-center gap-2">
                <span className="rounded border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-800">
                  Logged in
                </span>
                <button className="btn-secondary" onClick={logout}>Log out</button>
              </div>
            ) : (
              <LoginForm
                values={loginForm}
                onChange={(name, value) => setLoginForm((current) => ({ ...current, [name]: value }))}
                onSubmit={login}
              />
            )}
          </div>
        </header>

        {authError && <Alert tone="error">{authError}</Alert>}

        <nav className="mt-5 flex gap-2 border-b border-zinc-200">
          <TabButton active={activeView === "venues"} onClick={() => setActiveView("venues")}>Venues</TabButton>
          <TabButton active={activeView === "shortlist"} onClick={() => setActiveView("shortlist")}>Shortlist</TabButton>
        </nav>

        {activeView === "venues" ? (
          <>
            <section className="grid gap-4 py-5 lg:grid-cols-[minmax(0,1.2fr)_minmax(320px,0.8fr)]">
              <FilterPanel
                filters={filters}
                onChange={updateFilter}
                onSubmit={(event) => {
                  event.preventDefault();
                  fetchVenues();
                }}
                loading={venueLoading}
              />
              <AiSearchPanel
                query={aiQuery}
                setQuery={setAiQuery}
                onSubmit={startAiSearch}
                status={aiStatus}
                error={aiError}
                results={aiResults}
                onToggleShortlist={toggleShortlist}
                shortlistedIds={shortlistedIds}
              />
            </section>

            {venueError && <Alert tone="error">{venueError}</Alert>}
            <div className="mb-3 flex items-center justify-between text-sm text-zinc-600">
              <span>{pagination.count} venues</span>
              {venueLoading && <span>Loading venues...</span>}
            </div>
            <VenueGrid
              venues={venues}
              shortlistedIds={shortlistedIds}
              onToggleShortlist={toggleShortlist}
            />
            <Pagination
              previous={pagination.previous}
              next={pagination.next}
              onNavigate={fetchVenues}
            />
          </>
        ) : (
          <section className="py-5">
            <div className="mb-4 flex items-center justify-between">
              <div>
                <h2 className="text-xl font-semibold">Your shortlist</h2>
                <p className="text-sm text-zinc-600">{shortlist.length} venues saved</p>
              </div>
              <button className="btn-secondary" onClick={() => fetchShortlist()} disabled={!token || shortlistLoading}>
                Refresh
              </button>
            </div>
            {!token && <Alert tone="info">Log in with the demo user to view your shortlist.</Alert>}
            {shortlistError && <Alert tone="error">{shortlistError}</Alert>}
            {shortlistLoading ? (
              <p className="text-sm text-zinc-600">Loading shortlist...</p>
            ) : (
              <VenueGrid
                venues={shortlist.map((item) => item.venue)}
                shortlistedIds={shortlistedIds}
                onToggleShortlist={toggleShortlist}
              />
            )}
          </section>
        )}
      </div>
    </main>
  );
}

function FilterPanel({ filters, onChange, onSubmit, loading }) {
  return (
    <form className="panel" onSubmit={onSubmit}>
      <h2 className="panel-title">Filters</h2>
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Field label="City">
          <input className="input" value={filters.city} onChange={(event) => onChange("city", event.target.value)} />
        </Field>
        <Field label="Min capacity">
          <input className="input" type="number" min="0" value={filters.min_capacity} onChange={(event) => onChange("min_capacity", event.target.value)} />
        </Field>
        <Field label="Max capacity">
          <input className="input" type="number" min="0" value={filters.max_capacity} onChange={(event) => onChange("max_capacity", event.target.value)} />
        </Field>
        <Field label="Max price">
          <input className="input" type="number" min="0" value={filters.max_price} onChange={(event) => onChange("max_price", event.target.value)} />
        </Field>
      </div>
      <div className="mt-4 flex justify-end">
        <button className="btn-primary" disabled={loading}>{loading ? "Searching..." : "Apply filters"}</button>
      </div>
    </form>
  );
}

function LoginForm({ values, onChange, onSubmit }) {
  return (
    <form className="w-full rounded border border-zinc-200 bg-white p-3 md:w-[360px]" onSubmit={onSubmit}>
      <div className="grid gap-2 sm:grid-cols-2 md:grid-cols-1 lg:grid-cols-2">
        <Field label="Username">
          <input
            className="input"
            value={values.username}
            onChange={(event) => onChange("username", event.target.value)}
            autoComplete="username"
          />
        </Field>
        <Field label="Password">
          <input
            className="input"
            type="password"
            value={values.password}
            onChange={(event) => onChange("password", event.target.value)}
            autoComplete="current-password"
          />
        </Field>
      </div>
      <div className="mt-3 flex items-center justify-between gap-3">
        <p className="text-xs text-zinc-500">
          Demo: username <span className="font-medium text-zinc-700">demo</span>, password <span className="font-medium text-zinc-700">demo12345</span>
        </p>
        <button className="btn-primary shrink-0">Log in</button>
      </div>
    </form>
  );
}

function AiSearchPanel({ query, setQuery, onSubmit, status, error, results, onToggleShortlist, shortlistedIds }) {
  return (
    <section className="panel">
      <h2 className="panel-title">AI search</h2>
      <form onSubmit={onSubmit} className="flex gap-2">
        <input
          className="input"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="Modern London venue for 50 people with AV"
        />
        <button className="btn-primary shrink-0" disabled={status === "loading"}>
          {status === "loading" ? "Searching..." : "Search"}
        </button>
      </form>
      {status === "loading" && <p className="mt-3 text-sm text-zinc-600">Searching venues with AI...</p>}
      {error && <Alert tone="error">{error}</Alert>}
      {results.length > 0 && (
        <div className="mt-4 space-y-3">
          {results.map((result) => (
            <article key={result.venue.id} className="rounded border border-zinc-200 bg-white p-3">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <h3 className="font-medium">{result.venue.name}</h3>
                  <p className="text-sm text-zinc-600">{result.explanation}</p>
                </div>
                <button className="btn-secondary" onClick={() => onToggleShortlist(result.venue)}>
                  {shortlistedIds.has(result.venue.id) ? "Remove" : "Shortlist"}
                </button>
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}

function VenueGrid({ venues, shortlistedIds, onToggleShortlist }) {
  if (!venues.length) {
    return <p className="rounded border border-dashed border-zinc-300 px-4 py-8 text-center text-sm text-zinc-600">No venues to show.</p>;
  }

  return (
    <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      {venues.map((venue) => (
        <article key={venue.id} className="venue-card">
          <div>
            <div className="flex items-start justify-between gap-3">
              <h3 className="text-lg font-semibold">{venue.name}</h3>
              <span className="rounded bg-zinc-100 px-2 py-1 text-xs text-zinc-700">{venue.city}</span>
            </div>
            <p className="mt-2 line-clamp-3 text-sm text-zinc-600">{venue.description}</p>
          </div>
          <dl className="grid grid-cols-2 gap-2 text-sm">
            <Info label="Capacity" value={venue.capacity} />
            <Info label="Per day" value={`£${venue.price_per_day}`} />
          </dl>
          <div className="flex flex-wrap gap-2">
            {(venue.amenities || []).slice(0, 4).map((amenity) => (
              <span key={amenity} className="rounded border border-zinc-200 px-2 py-1 text-xs text-zinc-600">{amenity}</span>
            ))}
          </div>
          <button className={shortlistedIds.has(venue.id) ? "btn-secondary" : "btn-primary"} onClick={() => onToggleShortlist(venue)}>
            {shortlistedIds.has(venue.id) ? "Remove from shortlist" : "Shortlist"}
          </button>
        </article>
      ))}
    </section>
  );
}

function Pagination({ previous, next, onNavigate }) {
  if (!previous && !next) {
    return null;
  }
  return (
    <div className="mt-5 flex justify-end gap-2">
      <button className="btn-secondary" disabled={!previous} onClick={() => onNavigate(previous)}>Previous</button>
      <button className="btn-secondary" disabled={!next} onClick={() => onNavigate(next)}>Next</button>
    </div>
  );
}

function Field({ label, children }) {
  return (
    <label className="block">
      <span className="mb-1 block text-sm font-medium text-zinc-700">{label}</span>
      {children}
    </label>
  );
}

function Info({ label, value }) {
  return (
    <div className="rounded border border-zinc-200 bg-zinc-50 p-2">
      <dt className="text-xs text-zinc-500">{label}</dt>
      <dd className="font-medium">{value}</dd>
    </div>
  );
}

function Alert({ tone, children }) {
  const classes = tone === "error"
    ? "border-red-200 bg-red-50 text-red-800"
    : "border-blue-200 bg-blue-50 text-blue-800";
  return <div className={`my-4 rounded border px-4 py-3 text-sm ${classes}`}>{children}</div>;
}

function TabButton({ active, children, onClick }) {
  return (
    <button
      className={`border-b-2 px-4 py-3 text-sm font-medium ${active ? "border-zinc-950 text-zinc-950" : "border-transparent text-zinc-500 hover:text-zinc-900"}`}
      onClick={onClick}
    >
      {children}
    </button>
  );
}

createRoot(document.getElementById("root")).render(<App />);
