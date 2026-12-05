from django import forms

from .models import Aluno, Curso, Matricula


class AlunoForm(forms.ModelForm):
    class Meta:
        model = Aluno
        fields = ["nome", "email", "cpf", "endereco", "municipio"]
        widgets = {
            "nome": forms.TextInput(attrs={"placeholder": "Nome completo"}),
            "email": forms.EmailInput(attrs={"placeholder": "voce@exemplo.com"}),
            "cpf": forms.TextInput(attrs={"placeholder": "000.000.000-00", "inputmode": "numeric", "autocomplete": "off"}),
            "endereco": forms.TextInput(attrs={"placeholder": "Rua, número, bairro, cidade e CEP", "autocomplete": "street-address"}),
            "municipio": forms.Select(attrs={"autocomplete": "address-level2"}),
        }
        help_texts = {"cpf": "Campo opcional. Digite os 11 números, com ou sem pontuação.", "endereco": "Ao clicar em Ver mapa, este endereço será enviado ao Google Maps."}


class CursoForm(forms.ModelForm):
    class Meta:
        model = Curso
        fields = ["nome", "descricao", "carga_horaria", "categoria", "professor_responsavel", "horario_turma", "conteudo_programatico", "ativo"]
        widgets = {
            "descricao": forms.Textarea(attrs={"rows": 3}),
            "conteudo_programatico": forms.Textarea(attrs={"rows": 8, "placeholder": "Fundamentos do tema\nFerramentas e tecnologias\nAtividades práticas\nProjeto final"}),
            "professor_responsavel": forms.TextInput(attrs={"placeholder": "Nome do professor"}),
            "horario_turma": forms.TextInput(attrs={"placeholder": "Seg/Qua · 19h às 22h"}),
        }


class MatriculaForm(forms.ModelForm):
    class Meta:
        model = Matricula
        fields = ["aluno", "curso"]
        widgets = {"aluno": forms.Select(attrs={"class": "form-select"}), "curso": forms.Select(attrs={"class": "form-select"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["curso"].queryset = self.fields["curso"].queryset.filter(ativo=True)
