from app.tutoring.router import router as tutoring_router
from fastapi import FastAPI
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.auth.router import router as auth_router
from app.auth.learner import router as learner_router
from app.cke.router import router as cke_router
from app.cke_bank.router import router as cke_bank_router
from app.cke_assignments.router import router as cke_assignments_router
from app.plan_progress.router import router as plan_progress_router
from app.study_plans.router import router as study_plans_router
from app.progress.router import router as progress_router
from app.assessments.router import router as assessments_router
from app.ai.router import router as ai_router
from app.ai_materials.router import router as ai_materials_router
from app.ai_live.router import router as ai_live_router
from app.errors import install_error_handlers
from app.editions.router import router as editions_router
from app.generation.router import router as generation_router
from app.health import router as health_router
from app.materials.router import router as materials_router
from app.ready import router as ready_router
from app.settings import allowed_hosts
from app.students.router import router as students_router

from app.validation.router import router as validation_router

app = FastAPI(
    title="AgentAI Korepetycje — API",
    description="Etap 15: wersjonowany katalog źródeł CKE. Import offline, odczyt i wyszukiwanie bez AI.",
    version="0.15.0",
    redoc_url=None,
)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=allowed_hosts())
app.include_router(tutoring_router)
app.include_router(auth_router)
app.include_router(learner_router)
app.include_router(cke_router)
app.include_router(cke_bank_router)
app.include_router(cke_assignments_router)
app.include_router(study_plans_router)
app.include_router(plan_progress_router)
app.include_router(progress_router)
app.include_router(assessments_router)
app.include_router(ai_router)
app.include_router(ai_live_router)
app.include_router(ai_materials_router)
app.include_router(health_router)
app.include_router(ready_router)
app.include_router(students_router)
app.include_router(generation_router)
app.include_router(validation_router)
app.include_router(materials_router)
app.include_router(editions_router)
install_error_handlers(app)
