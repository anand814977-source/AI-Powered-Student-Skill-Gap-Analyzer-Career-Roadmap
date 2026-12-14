import React, { useEffect, useState } from "react";
import { Plus, Trash2 } from "lucide-react";
import { adminAPI, careerAPI, extractErrorMessage } from "../services/api";
import { useToast } from "../context/ToastContext";
import LoadingSpinner from "../components/LoadingSpinner";

export default function CareerManagementPage() {
  const toast = useToast();
  const [careers, setCareers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [form, setForm] = useState({
    title: "",
    slug: "",
    description: "",
    skillsText: "Python: 85, SQL: 75",
    coursesText: "Core Engineering Track",
    salary_range: "",
  });

  const load = () => {
    careerAPI
      .list()
      .then(({ data }) => setCareers(data.careers || []))
      .catch((err) => toast.error(extractErrorMessage(err)))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  const handleCreate = async (e) => {
    e.preventDefault();
    const required_skills = {};
    form.skillsText.split(",").forEach((item) => {
      const [k, v] = item.split(":");
      if (k && k.trim()) required_skills[k.trim()] = Number(v?.trim() || 75);
    });
    try {
      await adminAPI.createCareer({
        title: form.title,
        slug: form.slug || form.title.toLowerCase().replace(/\s+/g, "-"),
        description: form.description,
        required_skills,
        recommended_courses: form.coursesText.split(",").map((c) => c.trim()).filter(Boolean),
        salary_range: form.salary_range,
      });
      toast.success("Career role created.");
      setForm({ title: "", slug: "", description: "", skillsText: "Python: 85, SQL: 75", coursesText: "", salary_range: "" });
      load();
    } catch (err) {
      toast.error(extractErrorMessage(err));
    }
  };

  const handleDelete = async (id) => {
    try {
      await adminAPI.deleteCareer(id);
      toast.success("Career deleted.");
      setCareers((prev) => prev.filter((c) => c.id !== id));
    } catch (err) {
      toast.error(extractErrorMessage(err));
    }
  };

  if (loading) return <LoadingSpinner label="Loading careers..." />;

  return (
    <div className="space-y-6">
      <div className="glass-card p-6">
        <h1 className="text-2xl font-bold text-white">Career Management</h1>
        <p className="text-sm text-slate-400">Add or remove industry career benchmarks and skill requirements.</p>

        <form onSubmit={handleCreate} className="mt-5 grid gap-3 sm:grid-cols-2">
          <input
            className="input-field"
            placeholder="Career Title (e.g., Platform Engineer)"
            value={form.title}
            onChange={(e) => setForm({ ...form, title: e.target.value })}
            required
          />
          <input
            className="input-field"
            placeholder="Slug (e.g., platform-engineer)"
            value={form.slug}
            onChange={(e) => setForm({ ...form, slug: e.target.value })}
          />
          <input
            className="input-field sm:col-span-2"
            placeholder="Description (min 10 chars)"
            value={form.description}
            onChange={(e) => setForm({ ...form, description: e.target.value })}
            required
          />
          <input
            className="input-field"
            placeholder="Required Skills (Python: 85, SQL: 75)"
            value={form.skillsText}
            onChange={(e) => setForm({ ...form, skillsText: e.target.value })}
          />
          <input
            className="input-field"
            placeholder="Salary Range"
            value={form.salary_range}
            onChange={(e) => setForm({ ...form, salary_range: e.target.value })}
          />
          <div className="sm:col-span-2">
            <button type="submit" className="btn-primary">
              <Plus className="h-4 w-4" /> Add Career Role
            </button>
          </div>
        </form>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        {careers.map((c) => (
          <div key={c.id} className="glass-card flex items-start justify-between gap-4 p-5">
            <div>
              <h2 className="font-bold text-white">{c.title}</h2>
              <p className="mt-1 text-xs text-slate-400">{c.description}</p>
              <p className="mt-2 text-xs text-blue-300">
                Skills: {Object.entries(c.required_skills || {}).map(([k, v]) => `${k} (${v}%)`).join(", ")}
              </p>
            </div>
            <button
              type="button"
              onClick={() => handleDelete(c.id)}
              className="rounded-lg p-2 text-slate-400 hover:bg-rose-950/60 hover:text-rose-400"
              aria-label={`Delete ${c.title}`}
            >
              <Trash2 className="h-4 w-4" />
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
