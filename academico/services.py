from django.db import IntegrityError, transaction
from rest_framework.exceptions import APIException
from .models import Aluno, Curso, Matricula


class Conflito(Exception):
    pass


class ConflitoAPI(APIException):
    status_code = 409
    default_code = "conflito"

    def __init__(self, detail):
        super().__init__({"detail": detail})


def matricular(aluno: Aluno, curso: Curso) -> Matricula:
    if not curso.ativo:
        raise Conflito("Não é permitido matricular em curso inativo.")
    try:
        with transaction.atomic():
            return Matricula.objects.create(aluno=aluno, curso=curso)
    except IntegrityError as exc:
        raise Conflito("Este aluno já possui matrícula neste curso.") from exc


def excluir_aluno(aluno: Aluno) -> None:
    if aluno.matriculas.filter(status=Matricula.Status.ATIVA).exists():
        raise Conflito("Aluno possui matrículas ativas e não pode ser excluído.")
    if aluno.matriculas.exists():
        raise Conflito("Aluno possui matrículas no histórico e não pode ser excluído.")
    aluno.delete()


def excluir_curso(curso: Curso) -> None:
    if curso.matriculas.filter(status=Matricula.Status.ATIVA).exists():
        raise Conflito("Curso possui matrículas ativas e não pode ser excluído.")
    if curso.matriculas.exists():
        raise Conflito("Curso possui matrículas no histórico e não pode ser excluído.")
    curso.delete()
