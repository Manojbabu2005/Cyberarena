"""
FILE: tests/lab_helpers.py

PURPOSE: Shared builders for the lab tests.
"""
from app.extensions import db
from app.models import ContentStatus, Lab, LabSession, LabTask
from app.services.lab_service import hash_answer

API = "/api/v1/labs"


def make_lab(slug="demo-lab", template="linux-files", status=ContentStatus.PUBLISHED.value, author=None, course=None, **extra):
    token = {"linux-files": "hidden", "recon-pair": "http"}.get(template)
    lab = Lab(slug=slug, title=slug.replace("-", " ").title(), description="d", instructions="i", category="linux-fundamentals",
              template_key=template, status=status, author_id=author.id if author else None, course_id=course.id if course else None, **extra)
    lab.tasks = [LabTask(position=0, title="Fixed", hint="look closely", points=10, answer_hash=hash_answer("Forty Two"))]
    if token:
        lab.tasks.append(LabTask(position=1, title="Token", points=30, token_key=token))
    db.session.add(lab)
    db.session.commit()
    return lab


def start(client, headers, slug="demo-lab"):
    response = client.post(f"{API}/catalog/{slug}/start", headers=headers, json={})
    assert response.status_code == 201, response.get_json()
    return response.get_json()["data"]["session"]


def row(public_id) -> LabSession:
    db.session.expire_all()
    return db.session.execute(db.select(LabSession).filter_by(public_id=public_id)).scalar_one()
