"""Deterministic provider for local UI work and automated tests."""


class MockAIProvider:
    def generate_json(self, system_prompt, user_payload):
        feature = user_payload.get("feature")
        data = user_payload.get("data", {})
        profile = data.get("profile") or {}
        skills = [item.get("name", "") for item in profile.get("skills", []) if item.get("name")]
        if feature == "resume_analysis":
            return {
                "summary": "Mock analysis: your resume presents a useful starting point for review.",
                "strengths": ["Relevant profile information is present."],
                "improvement_areas": ["Add measurable outcomes to experience and project descriptions."],
                "skills_detected": skills[:10] or ["Add skills to your profile"],
                "target_role_fit": "This local mock does not assess real role fit.",
            }
        if feature == "career_guidance":
            return {
                "career_paths": [{
                    "title": "Software developer",
                    "reason": "This is a sample result from the local mock provider.",
                    "skills_to_develop": ["Problem solving", "Software design"],
                }],
                "next_steps": ["Add profile skills and interests, then switch to a configured provider for real guidance."],
            }
        if feature == "learning_roadmap":
            return {
                "target_role": data.get("target_role", "Target role"),
                "steps": [{
                    "week": 1,
                    "focus": "Build foundations",
                    "skills": ["Core concepts"],
                    "activities": ["Choose a small project to practise the target role's core skills."],
                }],
            }
        if feature == "resume_improvement":
            return {
                "suggestions": [{
                    "section": "Projects",
                    "issue": "The impact may be unclear.",
                    "suggestion": "Describe the result and your contribution with specific evidence.",
                }],
                "rewritten_bullets": ["Sample only: describe an action, the tools used, and the measurable result."],
            }
        if feature == "job_resume_comparison":
            return {
                "match_summary": "Sample comparison from the local mock provider.",
                "matched_skills": [],
                "missing_skills": [item.get("name", "") for item in data.get("job", {}).get("skills", [])][:10],
                "education_match": "The mock provider does not assess education fit.",
                "experience_match": "The mock provider does not assess experience fit.",
                "suggested_actions": ["Switch to a configured live provider for an actual comparison."],
            }
        return {}
