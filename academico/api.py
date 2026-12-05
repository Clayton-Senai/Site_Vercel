from django.db import IntegrityError
from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import APIException
from rest_framework.filters import SearchFilter
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

from .models import Aluno, Curso, Matricula
from .serializers import AlunoSerializer, CursoSerializer, MatriculaSerializer
from .services import Conflito, excluir_aluno, excluir_curso


class Conflict(APIException):
    status_code = 409
    default_detail = "Conflito com o estado atual do recurso."
    default_code = "conflict"


class AlunoViewSet(viewsets.ModelViewSet):
    queryset = Aluno.objects.all()
    serializer_class = AlunoSerializer
    filter_backends = [SearchFilter]
    search_fields = ["nome"]

    def get_queryset(self):
        qs = super().get_queryset()
        busca = self.request.query_params.get("busca", "").strip()
        return qs.filter(nome__icontains=busca) if busca else qs

    def perform_create(self, serializer):
        try:
            serializer.save()
        except IntegrityError as exc:
            raise Conflict("E-mail já cadastrado.") from exc

    def perform_update(self, serializer):
        try:
            serializer.save()
        except IntegrityError as exc:
            raise Conflict("E-mail já cadastrado.") from exc

    def perform_destroy(self, instance):
        try:
            excluir_aluno(instance)
        except Conflito as exc:
            raise Conflict(str(exc)) from exc

    @action(detail=True, methods=["get"])
    def cursos(self, request, pk=None):
        aluno = self.get_object()
        qs = Curso.objects.filter(matriculas__aluno=aluno).distinct()
        return Response(CursoSerializer(qs, many=True).data)


class CursoViewSet(viewsets.ModelViewSet):
    queryset = Curso.objects.all()
    serializer_class = CursoSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        ativo = self.request.query_params.get("ativo")
        if ativo in ("true", "false"):
            qs = qs.filter(ativo=(ativo == "true"))
        categoria = self.request.query_params.get("categoria")
        if categoria in Curso.Categoria.values:
            qs = qs.filter(categoria=categoria)
        return qs

    def perform_create(self, serializer):
        try:
            serializer.save()
        except IntegrityError as exc:
            raise Conflict("Já existe curso com este nome.") from exc

    def perform_update(self, serializer):
        try:
            serializer.save()
        except IntegrityError as exc:
            raise Conflict("Já existe curso com este nome.") from exc

    def perform_destroy(self, instance):
        try:
            excluir_curso(instance)
        except Conflito as exc:
            raise Conflict(str(exc)) from exc

    @action(detail=True, methods=["get"])
    def alunos(self, request, pk=None):
        curso = self.get_object()
        qs = Aluno.objects.filter(matriculas__curso=curso).distinct()
        return Response(AlunoSerializer(qs, many=True).data)


class MatriculaViewSet(viewsets.ModelViewSet):
    queryset = Matricula.objects.select_related("aluno", "curso").all()
    serializer_class = MatriculaSerializer
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_queryset(self):
        qs = super().get_queryset()
        for field in ("status", "aluno", "curso"):
            value = self.request.query_params.get(field)
            if value:
                qs = qs.filter(**{field: value})
        return qs

    def perform_create(self, serializer):
        try:
            serializer.save()
        except serializers.ValidationError as exc:
            detail = exc.detail.get("detail", "Dados inválidos.") if isinstance(exc.detail, dict) else "Dados inválidos."
            raise Conflict(str(detail[0] if isinstance(detail, list) else detail)) from exc


def exception_handler(exc, context):
    response = drf_exception_handler(exc, context)
    if response is not None:
        response.data = {"detail": response.data}
    return response

