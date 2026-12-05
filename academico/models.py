import re
import uuid

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


def validar_cpf(value):
    if not value:
        return
    cpf = re.sub(r"\D", "", value)
    if len(cpf) != 11 or len(set(cpf)) == 1:
        raise ValidationError("Informe um CPF válido com 11 dígitos.")
    for tamanho in (9, 10):
        soma = sum(int(digito) * peso for digito, peso in zip(cpf[:tamanho], range(tamanho + 1, 1, -1)))
        verificador = (soma * 10) % 11
        if verificador == 10:
            verificador = 0
        if verificador != int(cpf[tamanho]):
            raise ValidationError("Informe um CPF válido.")


class Aluno(models.Model):
    class MunicipioRMC(models.TextChoices):
        AMERICANA = "AMERICANA", "Americana"
        ARTUR_NOGUEIRA = "ARTUR_NOGUEIRA", "Artur Nogueira"
        CAMPINAS = "CAMPINAS", "Campinas"
        COSMOPOLIS = "COSMOPOLIS", "Cosmópolis"
        ENGENHEIRO_COELHO = "ENGENHEIRO_COELHO", "Engenheiro Coelho"
        HOLAMBRA = "HOLAMBRA", "Holambra"
        HORTOLANDIA = "HORTOLANDIA", "Hortolândia"
        INDAIATUBA = "INDAIATUBA", "Indaiatuba"
        ITATIBA = "ITATIBA", "Itatiba"
        JAGUARIUNA = "JAGUARIUNA", "Jaguariúna"
        MONTE_MOR = "MONTE_MOR", "Monte Mor"
        MORUNGABA = "MORUNGABA", "Morungaba"
        NOVA_ODESSA = "NOVA_ODESSA", "Nova Odessa"
        PAULINIA = "PAULINIA", "Paulínia"
        PEDREIRA = "PEDREIRA", "Pedreira"
        SANTA_BARBARA_DOESTE = "SANTA_BARBARA_DOESTE", "Santa Bárbara d'Oeste"
        SANTO_ANTONIO_DE_POSSE = "SANTO_ANTONIO_DE_POSSE", "Santo Antônio de Posse"
        SUMARE = "SUMARE", "Sumaré"
        VALINHOS = "VALINHOS", "Valinhos"
        VINHEDO = "VINHEDO", "Vinhedo"

    nome = models.CharField("Nome", max_length=150, db_index=True)
    email = models.EmailField("E-mail", max_length=254, unique=True)
    cpf = models.CharField("CPF", max_length=11, unique=True, null=True, blank=True, validators=[validar_cpf])
    endereco = models.CharField("Endereço", max_length=255, blank=True)
    municipio = models.CharField("Município (RMC)", max_length=24, choices=MunicipioRMC.choices, default=MunicipioRMC.CAMPINAS, db_index=True)
    codigo_matricula = models.CharField("Código de matrícula", max_length=10, unique=True, editable=False, db_index=True)
    data_cadastro = models.DateTimeField("Data de cadastro", auto_now_add=True)

    class Meta:
        ordering = ["nome"]
        verbose_name = "aluno"
        verbose_name_plural = "alunos"

    def save(self, *args, **kwargs):
        if self.pk:
            self.codigo_matricula = Aluno.objects.only("codigo_matricula").get(pk=self.pk).codigo_matricula
        elif not self.codigo_matricula:
            ano = timezone.now().year
            ultimo = Aluno.objects.filter(codigo_matricula__startswith=str(ano)).order_by("-codigo_matricula").values_list("codigo_matricula", flat=True).first()
            sequencia = int(ultimo[4:]) + 1 if ultimo else 1
            self.codigo_matricula = f"{ano}{sequencia:06d}"
        if self.cpf:
            self.cpf = re.sub(r"\D", "", self.cpf)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.nome} ({self.codigo_matricula})"

    @property
    def cpf_mascarado(self):
        return f"***.***.***-{self.cpf[-2:]}" if self.cpf else "—"


class Curso(models.Model):
    class Categoria(models.TextChoices):
        TECNOLOGIA = "TECNOLOGIA", "Tecnologia"
        INDUSTRIA = "INDUSTRIA", "Indústria"
        GESTAO = "GESTAO", "Gestão"

    nome = models.CharField("Nome", max_length=150, unique=True)
    descricao = models.CharField("Descrição", max_length=1000, blank=True)
    carga_horaria = models.PositiveIntegerField("Carga horária (horas)", validators=[MinValueValidator(1)])
    categoria = models.CharField("Área do curso", max_length=20, choices=Categoria.choices, default=Categoria.TECNOLOGIA, db_index=True)
    professor_responsavel = models.CharField("Professor responsável", max_length=150, blank=True)
    horario_turma = models.CharField("Horário da turma", max_length=100, blank=True)
    conteudo_programatico = models.TextField("Conteúdo programático", blank=True, help_text="Informe os principais módulos, tópicos e práticas do curso, um por linha.")
    ativo = models.BooleanField("Ativo", default=True)

    class Meta:
        ordering = ["nome"]
        verbose_name = "curso"
        verbose_name_plural = "cursos"
        constraints = [models.CheckConstraint(condition=models.Q(carga_horaria__gt=0), name="curso_carga_horaria_positiva")]

    def __str__(self):
        return self.nome


class Matricula(models.Model):
    class Status(models.TextChoices):
        ATIVA = "ATIVA", "Ativa"
        CANCELADA = "CANCELADA", "Cancelada"
        CONCLUIDA = "CONCLUIDA", "Concluída"

    aluno = models.ForeignKey(Aluno, on_delete=models.PROTECT, related_name="matriculas", verbose_name="Aluno")
    curso = models.ForeignKey(Curso, on_delete=models.PROTECT, related_name="matriculas", verbose_name="Curso")
    data_matricula = models.DateTimeField("Data da matrícula", auto_now_add=True)
    data_conclusao = models.DateField("Data de conclusão", null=True, blank=True, editable=False)
    codigo_verificacao = models.UUIDField("Código de verificação", default=uuid.uuid4, unique=True, editable=False)
    status = models.CharField("Status", max_length=10, choices=Status.choices, default=Status.ATIVA, db_index=True)

    class Meta:
        ordering = ["-data_matricula"]
        verbose_name = "matrícula"
        verbose_name_plural = "matrículas"
        constraints = [models.UniqueConstraint(fields=["aluno", "curso"], name="matricula_aluno_curso_unico")]

    def __str__(self):
        return f"{self.aluno.nome} — {self.curso.nome} ({self.get_status_display()})"

    @property
    def resultado(self):
        if self.status != self.Status.CONCLUIDA:
            return "EM_ANDAMENTO"
        return "APROVADO" if self.presenca_minima_atingida else "REPROVADO"

    @property
    def percentual_presenca(self):
        total = getattr(self, "total_frequencias", None)
        presentes = getattr(self, "frequencias_presentes", None)
        if total is None or presentes is None:
            resumo = self.frequencias.filter(presente__isnull=False).aggregate(
                total=models.Count("id"), presentes=models.Count("id", filter=models.Q(presente=True)),
            )
            total, presentes = resumo["total"], resumo["presentes"]
        return round(presentes * 100 / total, 1) if total else None

    @property
    def presenca_minima_atingida(self):
        percentual = self.percentual_presenca
        return percentual is not None and percentual >= 75

    def save(self, *args, **kwargs):
        status_anterior = None
        if self.pk:
            status_anterior = Matricula.objects.filter(pk=self.pk).values_list("status", flat=True).first()
        if self.status == self.Status.CONCLUIDA and status_anterior != self.Status.CONCLUIDA:
            self.data_conclusao = timezone.localdate()
        elif self.status != self.Status.CONCLUIDA:
            self.data_conclusao = None

        update_fields = kwargs.get("update_fields")
        if update_fields is not None and self.status != status_anterior:
            kwargs["update_fields"] = set(update_fields) | {"data_conclusao"}
        super().save(*args, **kwargs)


class Aula(models.Model):
    curso = models.ForeignKey(Curso, on_delete=models.PROTECT, related_name="aulas", verbose_name="Curso")
    data = models.DateField("Data da aula")
    conteudo = models.CharField("Conteúdo da aula", max_length=255, blank=True)
    criada_em = models.DateTimeField("Criada em", auto_now_add=True)

    class Meta:
        ordering = ["-data", "curso__nome"]
        constraints = [models.UniqueConstraint(fields=["curso", "data"], name="aula_curso_data_unica")]
        verbose_name = "aula"
        verbose_name_plural = "aulas"

    def __str__(self):
        return f"{self.curso.nome} — {self.data:%d/%m/%Y}"


class Presenca(models.Model):
    matricula = models.ForeignKey(Matricula, on_delete=models.CASCADE, related_name="frequencias", verbose_name="Matrícula")
    aula = models.ForeignKey(Aula, on_delete=models.CASCADE, related_name="presencas", verbose_name="Aula")
    presente = models.BooleanField("Presente", null=True, blank=True, default=None)

    class Meta:
        ordering = ["matricula__aluno__nome"]
        constraints = [models.UniqueConstraint(fields=["matricula", "aula"], name="presenca_matricula_aula_unica")]
        verbose_name = "presença"
        verbose_name_plural = "presenças"

    def clean(self):
        super().clean()
        if self.aula_id and self.matricula_id:
            if self.aula.curso_id != self.matricula.curso_id:
                raise ValidationError("A aula deve pertencer ao curso da matrícula.")

    def __str__(self):
        return f"{self.matricula.aluno.nome} — {self.aula}"
