import React, { useEffect, useState } from "react";
import { Save, Plus, Trash2, Loader2 } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { extractErrorMessage, studentAPI } from "../services/api";
import LoadingSpinner from "../components/LoadingSpinner";

export default function StudentProfilePage() {
  const { setUser } = useAuth();
  const toast = useToast();
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const [form, setForm] = useState({
    full_name: "",
    college_name: "",
    branch: "",
    academic_year: "3rd Year",
    bio: "",
    career_interests: [],
    technical_skills: {},
  });
  const [newSkillName, setNewSkillName] = useState("");
  const [newSkillVal, setNewSkillVal] = useState(60);
  const [newInterest, setNewInterest] = useState("");

  useEffect(() => {
    studentAPI
      .getProfile()
      .then(({ data }) => {
        setForm({
          full_name: data.full_name || "",
          college_name: data.college_name || "",
          branch: data.branch || "",
          academic_year: data.academic_year || "3rd Year",
          bio: data.bio || "",
          career_interests: data.career_interests || [],
          technical_skills: data.technical_skills || {},
        });
      })
      .catch((err) => toast.error(extractErrorMessage(err)))
      .finally(() => setLoading(false));
  }, [toast]);

  const addSkill = () => {
    const name = newSkillName.trim();
    if (!name) return;
    setForm((prev) => ({
      ...prev,
      technical_skills: {
        ...prev.technical_skills,
        [name]: Math.max(0, Math.min(100, Number(newSkillVal) || 0)),
      },
    }));
    setNewSkillName("");
    setNewSkillVal(60);
  };

  const removeSkill = (name) => {
    setForm((prev) => {
      const next = { ...prev.technical_skills };
      delete next[name];
      return { ...prev, technical_skills: next };
    });
  };

  const addInterest = () => {
    const val = newInterest.trim();
    if (!val || form.career_interests.includes(val)) return;
    setForm((prev) => ({ ...prev, career_interests: [...prev.career_interests, val] }));
    setNewInterest("");
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const { data } = await studentAPI.updateProfile(form);
      setUser(data);
      localStorage.setItem("skillgap_user", JSON.stringify(data));
      toast.success("Student profile updated successfully.");
    } catch (err) {
      toast.error(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <LoadingSpinner label="Loading profile..." />;

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Student Profile &amp; Technical Skills</h1>
        <p className="text-sm text-slate-400">
          Keep your academic details, verified skills, and career interests up to date.
        </p>
      </div>

      <form onSubmit={handleSave} className="glass-card space-y-6 p-6">
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-300">Full Name</label>
            <input
              className="input-field"
              value={form.full_name}
              onChange={(e) => setForm({ ...form, full_name: e.target.value })}
              required
            />
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-300">College Name</label>
            <input
              className="input-field"
              value={form.college_name}
              onChange={(e) => setForm({ ...form, college_name: e.target.value })}
            />
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-300">Branch / Department</label>
            <input
              className="input-field"
              value={form.branch}
              onChange={(e) => setForm({ ...form, branch: e.target.value })}
            />
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-300">Academic Year</label>
            <select
              className="input-field"
              value={form.academic_year}
              onChange={(e) => setForm({ ...form, academic_year: e.target.value })}
            >
              <option value="1st Year">1st Year</option>
              <option value="2nd Year">2nd Year</option>
              <option value="3rd Year">3rd Year</option>
              <option value="4th Year">4th Year</option>
              <option value="Graduate">Graduate</option>
            </select>
          </div>
        </div>

        <div>
          <label className="mb-1.5 block text-xs font-semibold text-slate-300">Bio / Summary</label>
          <textarea
            rows={3}
            className="input-field"
            value={form.bio}
            onChange={(e) => setForm({ ...form, bio: e.target.value })}
            placeholder="Share your projects, hackathons, and learning goals..."
          />
        </div>

        {/* Technical Skills Editor */}
        <div>
          <h2 className="mb-3 text-sm font-semibold text-white">Technical Skills (0 - 100%)</h2>
          <div className="mb-3 flex flex-wrap gap-2">
            <input
              className="input-field flex-1 min-w-[180px]"
              placeholder="Skill name (e.g., Python)"
              value={newSkillName}
              onChange={(e) => setNewSkillName(e.target.value)}
            />
            <input
              type="number"
              min={0}
              max={100}
              className="input-field w-28"
              value={newSkillVal}
              onChange={(e) => setNewSkillVal(e.target.value)}
            />
            <button type="button" onClick={addSkill} className="btn-secondary">
              <Plus className="h-4 w-4" /> Add Skill
            </button>
          </div>
          <div className="grid gap-2.5 sm:grid-cols-2">
            {Object.entries(form.technical_skills).map(([name, val]) => (
              <div
                key={name}
                className="flex items-center justify-between rounded-xl border border-slate-800 bg-navy-900/80 px-3.5 py-2.5"
              >
                <div>
                  <p className="text-sm font-medium text-white">{name}</p>
                  <p className="text-xs text-blue-400">{val}% proficiency</p>
                </div>
                <button
                  type="button"
                  onClick={() => removeSkill(name)}
                  className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-950/60 hover:text-rose-400"
                  aria-label={`Remove ${name}`}
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            ))}
          </div>
        </div>

        {/* Career Interests */}
        <div>
          <h2 className="mb-3 text-sm font-semibold text-white">Career Interests</h2>
          <div className="mb-3 flex gap-2">
            <input
              className="input-field flex-1"
              placeholder="Add interest (e.g., Machine Learning)"
              value={newInterest}
              onChange={(e) => setNewInterest(e.target.value)}
            />
            <button type="button" onClick={addInterest} className="btn-secondary">
              <Plus className="h-4 w-4" /> Add
            </button>
          </div>
          <div className="flex flex-wrap gap-2">
            {form.career_interests.map((interest) => (
              <span
                key={interest}
                className="inline-flex items-center gap-2 rounded-full border border-indigo-500/30 bg-indigo-500/15 px-3 py-1 text-xs font-medium text-indigo-200"
              >
                {interest}
                <button
                  type="button"
                  onClick={() =>
                    setForm((prev) => ({
                      ...prev,
                      career_interests: prev.career_interests.filter((x) => x !== interest),
                    }))
                  }
                  className="text-indigo-300 hover:text-white"
                >
                  &times;
                </button>
              </span>
            ))}
          </div>
        </div>

        <button type="submit" disabled={saving} className="btn-primary">
          {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
          {saving ? "Saving Profile..." : "Save Profile Changes"}
        </button>
      </form>
    </div>
  );
}
