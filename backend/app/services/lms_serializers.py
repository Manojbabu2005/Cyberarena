"""
FILE: app/services/lms_serializers.py

PURPOSE:
    Turns LMS model objects into JSON-ready dicts, in three "views":

      * public   — catalogue cards and syllabus (titles only, no lesson content)
      * student  — lesson content, resources, and quizzes WITHOUT answers
      * author   — everything, including which quiz options are correct

WHY ONE FILE:
    Keeping every serialiser together makes it easy to audit the most
    important rule of the quiz system: ``is_correct`` is only emitted by
    ``author_quiz``. Search this file for "is_correct" to verify.
"""
from app.utils.content import video_embed_url
from app.utils.time import iso


def category_dict(category):
    if category is None:
        return None
    return {"id": category.id, "slug": category.slug, "name": category.name}


def instructor_dict(user):
    if user is None:
        return None
    return {"id": user.id, "full_name": user.full_name}


def course_lessons(course):
    return [lesson for module in course.modules for lesson in module.lessons]


def course_card(course):
    lessons = course_lessons(course)
    return {
        "id": course.id,
        "slug": course.slug,
        "title": course.title,
        "summary": course.summary,
        "difficulty": course.difficulty,
        "category": category_dict(course.category),
        "instructor": instructor_dict(course.instructor),
        "estimated_minutes": course.estimated_minutes or sum(l.estimated_minutes for l in lessons),
        "module_count": len(course.modules),
        "lesson_count": len(lessons),
        "quiz_count": sum(1 for l in lessons if l.quiz is not None),
        "cover_image_url": course.cover_image_url,
        "status": course.status,
        "published_at": iso(course.published_at),
    }


def course_syllabus(course, completed_ids=frozenset()):
    """Module and lesson titles in order. Content is never included here."""
    return [
        {
            "id": module.id,
            "title": module.title,
            "description": module.description,
            "lessons": [
                {
                    "id": lesson.id,
                    "title": lesson.title,
                    "estimated_minutes": lesson.estimated_minutes,
                    "has_quiz": lesson.quiz is not None,
                    "has_video": bool(lesson.video_url),
                    "completed": lesson.id in completed_ids,
                }
                for lesson in module.lessons
            ],
        }
        for module in course.modules
    ]


def course_detail(course):
    data = course_card(course)
    data.update({"description": course.description, "prerequisites": course.prerequisites, "syllabus": course_syllabus(course)})
    return data


def path_card(path, courses):
    return {
        "id": path.id,
        "slug": path.slug,
        "title": path.title,
        "summary": path.summary,
        "difficulty": path.difficulty,
        "category": category_dict(path.category),
        "course_count": len(courses),
        "estimated_minutes": sum(course_card(c)["estimated_minutes"] for c in courses),
        "status": path.status,
    }


def resource_dict(resource):
    return {"id": resource.id, "title": resource.title, "url": resource.url, "resource_type": resource.resource_type}


def student_quiz(quiz):
    """Quiz for a learner: options are shown, correctness is NOT."""
    return {
        "id": quiz.id,
        "title": quiz.title,
        "pass_percentage": quiz.pass_percentage,
        "max_attempts": quiz.max_attempts,
        "questions": [
            {
                "id": q.id,
                "prompt": q.prompt,
                "question_type": q.question_type,
                "points": q.points,
                "options": [{"id": o.id, "text": o.text} for o in q.options],
            }
            for q in quiz.questions
        ],
    }


def author_quiz(quiz):
    """Full quiz for its author/admin — includes the answers."""
    if quiz is None:
        return None
    return {
        "id": quiz.id,
        "title": quiz.title,
        "pass_percentage": quiz.pass_percentage,
        "max_attempts": quiz.max_attempts,
        "questions": [
            {
                "id": q.id,
                "prompt": q.prompt,
                "question_type": q.question_type,
                "explanation": q.explanation,
                "points": q.points,
                "options": [{"id": o.id, "text": o.text, "is_correct": o.is_correct} for o in q.options],
            }
            for q in quiz.questions
        ],
    }


def lesson_body(lesson):
    return {
        "id": lesson.id,
        "title": lesson.title,
        "content": lesson.content,
        "video_url": lesson.video_url,
        "video_embed_url": video_embed_url(lesson.video_url),
        "estimated_minutes": lesson.estimated_minutes,
        "resources": [resource_dict(r) for r in lesson.resources],
    }


def author_course_tree(course):
    data = course_card(course)
    data.update(
        {
            "description": course.description,
            "prerequisites": course.prerequisites,
            "category_id": course.category_id,
            "instructor_id": course.instructor_id,
            "fixed_minutes": course.estimated_minutes,  # 0 = sum of the lessons
            "updated_at": iso(course.updated_at),
            "modules": [
                {
                    "id": m.id,
                    "title": m.title,
                    "description": m.description,
                    "position": m.position,
                    "lessons": [
                        {**lesson_body(l), "position": l.position, "quiz": author_quiz(l.quiz)} for l in m.lessons
                    ],
                }
                for m in course.modules
            ],
        }
    )
    return data
