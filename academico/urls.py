from django.urls import path
from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("dashboard/exportar/", views.dashboard_exportar, name="dashboard_exportar"),
    path("alunos/", views.alunos_lista, name="alunos_lista"),
    path("alunos/novo/", views.aluno_form, name="aluno_novo"),
    path("alunos/<int:pk>/editar/", views.aluno_form, name="aluno_editar"),
    path("alunos/<int:pk>/excluir/", views.aluno_excluir, name="aluno_excluir"),
    path("alunos/<int:pk>/cursos/", views.aluno_cursos, name="aluno_cursos"),
    path("alunos/<int:pk>/mapa/", views.aluno_mapa, name="aluno_mapa"),
    path("cursos/", views.cursos_lista, name="cursos_lista"),
    path("cursos/novo/", views.curso_form, name="curso_novo"),
    path("cursos/<int:pk>/editar/", views.curso_form, name="curso_editar"),
    path("cursos/<int:pk>/excluir/", views.curso_excluir, name="curso_excluir"),
    path("cursos/<int:pk>/alunos/", views.curso_alunos, name="curso_alunos"),
    path("matriculas/", views.matriculas_lista, name="matriculas_lista"),
    path("frequencias/", views.frequencias_lista, name="frequencias_lista"),
    path("frequencias/nova/", views.frequencia_nova, name="frequencia_nova"),
    path("frequencias/<int:pk>/", views.frequencia_chamada, name="frequencia_chamada"),
    path("matriculas/nova/", views.matricula_nova, name="matricula_nova"),
    path("matriculas/<int:pk>/status/", views.matricula_status, name="matricula_status"),
    path("matriculas/<int:pk>/presenca/", views.matricula_presenca, name="matricula_presenca"),
    path("matriculas/<int:pk>/certificado/", views.matricula_certificado, name="matricula_certificado"),
    path("certificados/validar/<uuid:codigo>/", views.certificado_validar, name="certificado_validar"),
    path("matriculas/<int:pk>/excluir/", views.matricula_excluir, name="matricula_excluir"),
]
