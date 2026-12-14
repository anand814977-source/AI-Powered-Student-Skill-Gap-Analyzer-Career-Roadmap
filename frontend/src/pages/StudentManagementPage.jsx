import React, { useEffect, useState } from "react";
import { Search, UserCheck, UserX } from "lucide-react";
import { adminAPI, extractErrorMessage } from "../services/api";
import { useToast } from "../context/ToastContext";
import LoadingSpinner from "../components/LoadingSpinner";

export default function StudentManagementPage() {
  const toast = useToast();
  const [students, setStudents] = useState([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);

  const fetchStudents = async (query = "") => {
    setLoading(true);
    try {
      const { data } = await adminAPI.students({ search: query || undefined, limit: 50 });
      setStudents(data.students || []);
    } catch (err) {
      toast.error(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchStudents();
  }, []);

  const toggleStatus = async (student) => {
    try {
      await adminAPI.toggleStudentStatus(student.id, !student.is_active);
      setStudents((prev) =>
        prev.map((s) => (s.id === student.id ? { ...s, is_active: !s.is_active } : s))
      );
      toast.success(`Student ${student.full_name} ${!student.is_active ? "activated" : "deactivated"}.`);
    } catch (err) {
      toast.error(extractErrorMessage(err));
    }
  };

  return (
    <div className="space-y-6">
      <div className="glass-card flex flex-col justify-between gap-4 p-6 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold text-white">Student Management</h1>
          <p className="text-sm text-slate-400">View registered students, academic branches, and account status.</p>
        </div>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            fetchStudents(search);
          }}
          className="flex gap-2"
        >
          <input
            className="input-field w-64"
            placeholder="Search name, email, college..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <button type="submit" className="btn-primary">
            <Search className="h-4 w-4" />
          </button>
        </form>
      </div>

      {loading ? (
        <LoadingSpinner label="Loading students..." />
      ) : (
        <div className="glass-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-navy-900/80 text-xs uppercase text-slate-400">
                <tr>
                  <th className="px-6 py-3">Student</th>
                  <th className="px-6 py-3">College &amp; Branch</th>
                  <th className="px-6 py-3">Skills Tracked</th>
                  <th className="px-6 py-3">Status</th>
                  <th className="px-6 py-3">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {students.map((s) => (
                  <tr key={s.id}>
                    <td className="px-6 py-3.5">
                      <p className="font-semibold text-white">{s.full_name}</p>
                      <p className="text-xs text-slate-400">{s.email}</p>
                    </td>
                    <td className="px-6 py-3.5 text-xs text-slate-300">
                      {s.college_name || "N/A"} &bull; {s.branch || "N/A"} ({s.academic_year})
                    </td>
                    <td className="px-6 py-3.5 text-xs text-blue-300">
                      {Object.keys(s.technical_skills || {}).length} skills
                    </td>
                    <td className="px-6 py-3.5">
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${
                          s.is_active
                            ? "bg-emerald-500/15 text-emerald-300"
                            : "bg-rose-500/15 text-rose-300"
                        }`}
                      >
                        {s.is_active ? "Active" : "Disabled"}
                      </span>
                    </td>
                    <td className="px-6 py-3.5">
                      <button
                        type="button"
                        onClick={() => toggleStatus(s)}
                        className="btn-secondary px-3 py-1.5 text-xs"
                      >
                        {s.is_active ? <UserX className="h-3.5 w-3.5" /> : <UserCheck className="h-3.5 w-3.5" />}
                        {s.is_active ? "Disable" : "Activate"}
                      </button>
                    </td>
                  </tr>
                ))}
                {!students.length && (
                  <tr>
                    <td colSpan={5} className="px-6 py-8 text-center text-slate-400">
                      No students found.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
