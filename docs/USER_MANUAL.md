# User Manual

## For Students
1. **Register & Profile:** Sign up on `/register`, enter your college, branch, academic year, initial technical skills, and career interests. Update anytime in `/profile`.
2. **Skill Assessments:** Open `/assessments`, pick any of the 13 categories and difficulty level, answer the timed quiz, and review question-by-question explanations.
3. **Skill Gap Analysis:** Visit `/skill-gap`, pick a target career, and view your skill radar, strong/weak/missing breakdown, and Gemini + RAG guidance.
4. **Career Recommendations:** Visit `/careers` to see compatibility scores across all 7 tech roles, inspect details (`/careers/:id`), and save your target career goal.
5. **Career Roadmap & Progress:** Open `/roadmap` to generate a Beginner/Intermediate/Advanced roadmap and update task statuses (`pending`, `in_progress`, `completed`) on `/roadmap` or `/progress`.

## For Administrators
1. Sign in at `/admin/login` using the seeded administrator credentials configured in `.env`.
2. Monitor total students, assessment averages, and integration health on `/admin/dashboard`.
3. Manage student account status on `/admin/students`, career benchmarks on `/admin/careers`, and learning resources on `/admin/resources`.
