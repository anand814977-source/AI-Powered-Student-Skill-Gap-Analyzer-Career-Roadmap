# Database Design (MongoDB Atlas)

## Collections (12)
1. `users`: Student and Admin accounts (`id` unique, `email` unique, `role`, `password_hash`, `college_name`, `branch`, `academic_year`, `technical_skills`, `verified_assessment_scores`, `career_interests`, `target_career_id`, `is_active`, `is_seed`, timestamps).
2. `assessments`: Submitted assessment attempts (`id`, `user_id`, `category`, `difficulty`, `total_questions`, `correct_answers`, `score_percentage`, `time_taken_seconds`, `difficulty_breakdown`, `question_reviews`, `answers`, `created_at`).
3. `questions`: Seeded MCQ question bank (`id`, `category`, `difficulty`, `prompt`, `options`, `correct_option`, `explanation`, `tags`, `is_seed`).
4. `skills`: Canonical skill definitions (`id`, `name` unique, `category`, `description`, `is_seed`).
5. `career_roles`: Target career benchmarks (`id`, `slug` unique, `title`, `description`, `required_skills`, `recommended_courses`, `career_opportunities`, `relevant_branches`, `salary_range`, `is_seed`).
6. `skill_gap_reports`: Persisted skill gap analyses (`id`, `user_id`, `career_id`, `overall_skill_score`, `overall_gap_percentage`, `readiness_percentage`, `strong_skills`, `weak_skills`, `missing_skills`, `comparisons`, `ai_explanation`, `ai_status`, `rag_sources`, `created_at`).
7. `career_recommendations`: Ranked compatibility snapshots per student (`id`, `user_id`, `recommendations`, `ai_status`, `created_at`).
8. `roadmaps`: Personalized 3-tier roadmaps (`id`, `user_id`, `career_id`, `levels`, `weekly_goals`, `monthly_milestones`, `tasks`, `progress_percentage`, `ai_status`, timestamps).
9. `learning_resources`: Curated courses and documentation (`id`, `title`, `category`, `provider`, `level`, `url`, `resource_type`, `is_seed`).
10. `progress_tracking`: Normalized task completion summaries linked by `user_id` and `roadmap_id`.
11. `rag_documents`: Chunked career knowledge documents with dense `embedding` vectors (`id`, `chunk_key`, `title`, `doc_type`, `source`, `content`, `embedding`, `has_embedding`).
12. `ai_usage_logs`: Audit trail of Gemini, n8n, and OpenClaw executions with token metrics and error messages.

## MongoDB Atlas Vector Search Index Definition
Create a Vector Search index named `rag_vector_index` on collection `rag_documents` in MongoDB Atlas:
```json
{
  "fields": [
    {
      "type": "vector",
      "path": "embedding",
      "numDimensions": 768,
      "similarity": "cosine"
    },
    {
      "type": "filter",
      "path": "doc_type"
    }
  ]
}
```

## Initialization & Seeding
- `scripts/initialize_database.py` creates all 12 collections and applies unique + compound query indexes.
- `scripts/seed_database.py` idempotently seeds skills, 7 careers, 39 MCQ questions across 13 categories, 10 learning resources, admin account, and RAG knowledge chunks (`is_seed: true`).
