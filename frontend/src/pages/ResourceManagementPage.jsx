import React, { useEffect, useState } from "react";
import { Plus, Trash2, ExternalLink } from "lucide-react";
import { adminAPI, extractErrorMessage, resourceAPI } from "../services/api";
import { useToast } from "../context/ToastContext";
import LoadingSpinner from "../components/LoadingSpinner";

export default function ResourceManagementPage() {
  const toast = useToast();
  const [resources, setResources] = useState([]);
  const [loading, setLoading] = useState(true);
  const [form, setForm] = useState({
    title: "",
    category: "Python",
    provider: "",
    level: "beginner",
    url: "",
    resource_type: "Course",
    description: "",
  });

  const load = () => {
    resourceAPI
      .list({ limit: 100 })
      .then(({ data }) => setResources(data.resources || []))
      .catch((err) => toast.error(extractErrorMessage(err)))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  const handleCreate = async (e) => {
    e.preventDefault();
    try {
      await adminAPI.createResource(form);
      toast.success("Learning resource added.");
      setForm({ title: "", category: "Python", provider: "", level: "beginner", url: "", resource_type: "Course", description: "" });
      load();
    } catch (err) {
      toast.error(extractErrorMessage(err));
    }
  };

  const handleDelete = async (id) => {
    try {
      await adminAPI.deleteResource(id);
      toast.success("Resource removed.");
      setResources((prev) => prev.filter((r) => r.id !== id));
    } catch (err) {
      toast.error(extractErrorMessage(err));
    }
  };

  if (loading) return <LoadingSpinner label="Loading learning resources..." />;

  return (
    <div className="space-y-6">
      <div className="glass-card p-6">
        <h1 className="text-2xl font-bold text-white">Learning Resource Management</h1>
        <p className="text-sm text-slate-400">Curate courses, documentation, and practice tracks for student roadmaps.</p>

        <form onSubmit={handleCreate} className="mt-5 grid gap-3 sm:grid-cols-2">
          <input
            className="input-field"
            placeholder="Resource Title"
            value={form.title}
            onChange={(e) => setForm({ ...form, title: e.target.value })}
            required
          />
          <input
            className="input-field"
            placeholder="Category (e.g., Python, SQL)"
            value={form.category}
            onChange={(e) => setForm({ ...form, category: e.target.value })}
            required
          />
          <input
            className="input-field"
            placeholder="Provider (e.g., FastAPI, Coursera)"
            value={form.provider}
            onChange={(e) => setForm({ ...form, provider: e.target.value })}
          />
          <select
            className="input-field"
            value={form.level}
            onChange={(e) => setForm({ ...form, level: e.target.value })}
          >
            <option value="beginner">Beginner</option>
            <option value="intermediate">Intermediate</option>
            <option value="advanced">Advanced</option>
          </select>
          <input
            className="input-field sm:col-span-2"
            placeholder="Resource URL (https://...)"
            value={form.url}
            onChange={(e) => setForm({ ...form, url: e.target.value })}
            required
          />
          <div className="sm:col-span-2">
            <button type="submit" className="btn-primary">
              <Plus className="h-4 w-4" /> Add Learning Resource
            </button>
          </div>
        </form>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        {resources.map((r) => (
          <div key={r.id} className="glass-card flex items-start justify-between gap-3 p-5">
            <div>
              <h2 className="font-semibold text-white">{r.title}</h2>
              <p className="mt-1 text-xs text-slate-400">
                {r.category} &bull; {r.level} &bull; {r.provider}
              </p>
              <a
                href={r.url}
                target="_blank"
                rel="noreferrer"
                className="mt-2 inline-flex items-center gap-1 text-xs text-blue-400 hover:underline"
              >
                Open Resource <ExternalLink className="h-3 w-3" />
              </a>
            </div>
            <button
              type="button"
              onClick={() => handleDelete(r.id)}
              className="rounded-lg p-2 text-slate-400 hover:bg-rose-950/60 hover:text-rose-400"
              aria-label={`Delete ${r.title}`}
            >
              <Trash2 className="h-4 w-4" />
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
