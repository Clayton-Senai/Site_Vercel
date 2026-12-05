from rest_framework import serializers

from .models import Aluno, Curso, Matricula, validar_cpf
from .services import Conflito, ConflitoAPI, matricular


class AlunoSerializer(serializers.ModelSerializer):
    cpf = serializers.CharField(required=False, allow_null=True, allow_blank=True, max_length=20)

    class Meta:
        model = Aluno
        fields = ["id", "nome", "email", "cpf", "endereco", "municipio", "codigo_matricula", "data_cadastro"]
        read_only_fields = ["id", "codigo_matricula", "data_cadastro"]
        extra_kwargs = {"email": {"validators": []}, "cpf": {"validators": []}}

    def validate_email(self, value):
        query = Aluno.objects.filter(email__iexact=value)
        if self.instance:
            query = query.exclude(pk=self.instance.pk)
        if query.exists():
            raise ConflitoAPI("E-mail já cadastrado.")
        return value

    def validate_cpf(self, value):
        if not value:
            return None
        import re
        from django.core.exceptions import ValidationError
        cpf = re.sub(r"\D", "", value)
        try:
            validar_cpf(cpf)
        except ValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc
        query = Aluno.objects.filter(cpf=cpf)
        if self.instance:
            query = query.exclude(pk=self.instance.pk)
        if query.exists():
            raise ConflitoAPI("CPF já cadastrado.")
        return cpf


class CursoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Curso
        fields = ["id", "nome", "descricao", "carga_horaria", "categoria", "professor_responsavel", "horario_turma", "conteudo_programatico", "ativo"]
        extra_kwargs = {"nome": {"validators": []}}

    def validate_nome(self, value):
        query = Curso.objects.filter(nome__iexact=value)
        if self.instance:
            query = query.exclude(pk=self.instance.pk)
        if query.exists():
            raise ConflitoAPI("Já existe curso com este nome.")
        return value


class MatriculaSerializer(serializers.ModelSerializer):
    aluno_id = serializers.PrimaryKeyRelatedField(source="aluno", queryset=Aluno.objects.all())
    curso_id = serializers.PrimaryKeyRelatedField(source="curso", queryset=Curso.objects.all())
    aluno_nome = serializers.CharField(source="aluno.nome", read_only=True)
    curso_nome = serializers.CharField(source="curso.nome", read_only=True)
    percentual_presenca = serializers.FloatField(read_only=True, allow_null=True)
    resultado = serializers.CharField(read_only=True)

    class Meta:
        model = Matricula
        fields = ["id", "aluno_id", "aluno_nome", "curso_id", "curso_nome", "data_matricula", "data_conclusao", "status", "percentual_presenca", "presenca_minima_atingida", "resultado"]
        read_only_fields = ["id", "data_matricula", "data_conclusao", "aluno_nome", "curso_nome", "percentual_presenca", "presenca_minima_atingida", "resultado"]
        validators = []

    def create(self, validated_data):
        try:
            return matricular(validated_data["aluno"], validated_data["curso"])
        except Conflito as exc:
            raise serializers.ValidationError({"detail": str(exc)}) from exc

