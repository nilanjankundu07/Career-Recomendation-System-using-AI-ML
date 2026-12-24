from fractions import Fraction
from typing import Any, Dict

from fastapi import APIRouter, HTTPException
from models.student import Student
from models.db_models import StudentDB, CareerDB
from database import SessionLocal

router = APIRouter()

MAX_SKILL_RATING = 10
TECH_WEIGHT = 0.8
SOFT_WEIGHT = 0.2


def _calculate_career_metrics(student: Student) -> Dict[str, Dict[str, Any]]:
    # Primary language strength + breadth across Java, C++, and C
    langs = sorted(
        [student.java_skill, student.cpp_skill, student.c_skill],
        reverse=True,
    )
    primary_lang = langs[0]
    secondary_lang = round((langs[1] + langs[2]) / 2)

    # Separate technical skills (80%) from soft/general skills (20%)
    # so shorter career definitions aren't artificially inflated by soft skills.
    career_profiles = {
        "Software Engineer": {
            "tech": [
                (primary_lang, 3),
                (secondary_lang, 1),
                (student.web_development_skill, 2),
                (student.dsa_skill, 2),
                (student.git_github_skill, 1),
            ],
            "soft": [
                (student.problem_solving, 2),
                (student.logical_reasoning, 2),
                (student.communication, 1),
            ],
        },
        "Data Analyst": {
            "tech": [
                (student.sql_skill, 3),
                (student.data_analysis_skill, 2),
                (student.ms_excel_skill, 1),
                (student.power_bi_skill, 1),
                (student.tableau_skill, 1),
                (student.statistics_skill, 1),
                (student.data_visualization_skill, 1),
            ],
            "soft": [
                (student.analytical_thinking, 2),
                (student.problem_solving, 1),
                (student.communication, 1),
            ],
        },
        "Data Scientist": {
            "tech": [
                (student.python_skill, 3),
                (student.machine_learning_skill, 2),
                (student.data_analysis_skill, 2),
                (student.statistics_skill, 2),
            ],
            "soft": [
                (student.analytical_thinking, 2),
                (student.problem_solving, 2),
                (student.communication, 1),
            ],
        },
        "ML Engineer": {
            "tech": [
                (student.python_skill, 3),
                (student.machine_learning_skill, 3),
                (student.statistics_skill, 1),
                (student.dsa_skill, 1),
                (student.git_github_skill, 1),
            ],
            "soft": [
                (student.problem_solving, 2),
                (student.logical_reasoning, 2),
                (student.communication, 1),
            ],
        },
        "Database Administrator": {
            "tech": [
                (student.sql_skill, 3),
                (student.database_management_skill, 3),
            ],
            "soft": [
                (student.logical_reasoning, 2),
                (student.problem_solving, 1),
                (student.communication, 1),
            ],
        },
        "Cloud Engineer": {
            "tech": [
                (student.cloud_computing_skill, 3),
                (student.devops_skill, 3),
                (student.networking_cybersecurity_skill, 1),
                (student.git_github_skill, 1),
            ],
            "soft": [
                (student.problem_solving, 2),
                (student.logical_reasoning, 1),
                (student.communication, 1),
            ],
        },
        "Cybersecurity Analyst": {
            "tech": [
                (student.networking_cybersecurity_skill, 4),
                (student.c_skill, 1),
                (student.python_skill, 1),
            ],
            "soft": [
                (student.logical_reasoning, 2),
                (student.problem_solving, 2),
                (student.communication, 1),
            ],
        },
    }

    metrics: Dict[str, Dict[str, Any]] = {}
    for career_name, groups in career_profiles.items():
        tech_raw = sum(value * weight for value, weight in groups["tech"])
        tech_max = sum(MAX_SKILL_RATING * weight for _, weight in groups["tech"])

        soft_raw = sum(value * weight for value, weight in groups["soft"])
        soft_max = sum(MAX_SKILL_RATING * weight for _, weight in groups["soft"])

        tech_pct = (tech_raw / tech_max) * 100 if tech_max else 0.0
        soft_pct = (soft_raw / soft_max) * 100 if soft_max else 0.0

        combined_pct = round((TECH_WEIGHT * tech_pct) + (SOFT_WEIGHT * soft_pct), 1)
        combined_raw = tech_raw + soft_raw
        combined_max = tech_max + soft_max

        metrics[career_name] = {
            "raw": combined_raw,
            "max": combined_max,
            "ratio": Fraction(round(combined_pct * 10), 1000),
            "percentage": combined_pct,
        }
    return metrics


@router.post("/recommend")
def recommend_career(student: Student):
    db = SessionLocal()

    try:
        metrics = _calculate_career_metrics(student)

        ranked = sorted(
            metrics.items(),
            key=lambda item: (-item[1]["ratio"], -item[1]["raw"], item[0]),
        )

        recommended_name, best_metric = ranked[0]
        tied_careers = [
            name for name, m in ranked if m["ratio"] == best_metric["ratio"]
        ]

        career_rows = (
            db.query(CareerDB)
            .filter(CareerDB.name.in_(list(metrics.keys())))
            .all()
        )
        career_map = {row.name: row for row in career_rows}

        if recommended_name not in career_map:
            raise HTTPException(
                status_code=500,
                detail=(
                    f"Career '{recommended_name}' not found in careers table. "
                    "Run add_careers.py to seed missing careers."
                ),
            )

        career_record = career_map[recommended_name]

        new_student = StudentDB(
            name=student.name,
            education=student.education,
            cgpa=student.cgpa,
            java_skill=student.java_skill,
            python_skill=student.python_skill,
            sql_skill=student.sql_skill,
            web_development_skill=student.web_development_skill,
            data_analysis_skill=student.data_analysis_skill,
            machine_learning_skill=student.machine_learning_skill,
            database_management_skill=student.database_management_skill,
            cloud_computing_skill=student.cloud_computing_skill,
            networking_cybersecurity_skill=student.networking_cybersecurity_skill,
            ms_excel_skill=student.ms_excel_skill,
            power_bi_skill=student.power_bi_skill,
            tableau_skill=student.tableau_skill,
            statistics_skill=student.statistics_skill,
            data_visualization_skill=student.data_visualization_skill,
            c_skill=student.c_skill,
            cpp_skill=student.cpp_skill,
            dsa_skill=student.dsa_skill,
            devops_skill=student.devops_skill,
            git_github_skill=student.git_github_skill,
            problem_solving=student.problem_solving,
            analytical_thinking=student.analytical_thinking,
            logical_reasoning=student.logical_reasoning,
            communication=student.communication,
            interest=student.interest,
            experience=student.experience,
        )

        db.add(new_student)
        db.commit()
        db.refresh(new_student)

        career_scores = {name: m["percentage"] for name, m in ranked}
        raw_scores = {name: m["raw"] for name, m in ranked}
        max_scores = {name: m["max"] for name, m in ranked}
        top_matches = [
            {
                "career_id": career_map[name].id if name in career_map else None,
                "name": name,
                "score": m["percentage"],
                "raw_score": m["raw"],
                "max_score": m["max"],
            }
            for name, m in ranked[:4]
        ]

        return {
            "student_id": new_student.id,
            "career_id": career_record.id,
            "recommended_career": career_record.name,
            "career_scores": career_scores,
            "raw_scores": raw_scores,
            "max_scores": max_scores,
            "top_matches": top_matches,
            "is_tie": len(tied_careers) > 1,
            "tied_careers": tied_careers,
        }

    except HTTPException:
        raise
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()