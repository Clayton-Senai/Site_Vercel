from rest_framework.routers import DefaultRouter
from .api import AlunoViewSet, CursoViewSet, MatriculaViewSet

router = DefaultRouter()
router.register("alunos", AlunoViewSet)
router.register("cursos", CursoViewSet)
router.register("matriculas", MatriculaViewSet)
urlpatterns = router.urls
