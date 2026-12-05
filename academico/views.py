from django.contrib import messages
from django.core.paginator import Paginator
from django.db import IntegrityError
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.http import Http404, HttpResponse, HttpResponseBadRequest, HttpResponseRedirect
from django.urls import reverse
from urllib.parse import quote_plus
from django.utils.dateparse import parse_date
from django.utils import timezone
from io import BytesIO
import base64
import qrcode
import qrcode.image.svg
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from .forms import AlunoForm, CursoForm, MatriculaForm
from .models import Aluno, Aula, Curso, Matricula, Presenca
from .services import Conflito, excluir_aluno, excluir_curso, matricular


RMC_MAP_POSITIONS = {
    "AMERICANA": (23, 39), "ARTUR_NOGUEIRA": (41, 19), "CAMPINAS": (57, 55),
    "COSMOPOLIS": (39, 29), "ENGENHEIRO_COELHO": (38, 8), "HOLAMBRA": (54, 26),
    "HORTOLANDIA": (47, 56), "INDAIATUBA": (39, 84), "ITATIBA": (82, 72),
    "JAGUARIUNA": (60, 37), "MONTE_MOR": (28, 70), "MORUNGABA": (80, 48),
    "NOVA_ODESSA": (29, 46), "PAULINIA": (43, 46), "PEDREIRA": (75, 39),
    "SANTA_BARBARA_DOESTE": (14, 48), "SANTO_ANTONIO_DE_POSSE": (70, 22),
    "SUMARE": (32, 55), "VALINHOS": (62, 73), "VINHEDO": (67, 81),
}

# Coordenadas aproximadas dos centros municipais da RMC; não representam
# endereços residenciais dos alunos.
RMC_CENTERS = {
    "AMERICANA": (-22.737, -47.333), "ARTUR_NOGUEIRA": (-22.573, -47.172),
    "CAMPINAS": (-22.906, -47.061), "COSMOPOLIS": (-22.645, -47.196),
    "ENGENHEIRO_COELHO": (-22.489, -47.211), "HOLAMBRA": (-22.633, -47.058),
    "HORTOLANDIA": (-22.858, -47.220), "INDAIATUBA": (-23.082, -47.211),
    "ITATIBA": (-23.005, -46.839), "JAGUARIUNA": (-22.705, -46.985),
    "MONTE_MOR": (-22.947, -47.315), "MORUNGABA": (-22.882, -46.789),
    "NOVA_ODESSA": (-22.778, -47.295), "PAULINIA": (-22.762, -47.154),
    "PEDREIRA": (-22.741, -46.901), "SANTA_BARBARA_DOESTE": (-22.755, -47.414),
    "SANTO_ANTONIO_DE_POSSE": (-22.606, -46.919), "SUMARE": (-22.821, -47.266),
    "VALINHOS": (-22.971, -46.996), "VINHEDO": (-23.030, -46.975),
}
RMC_CHART_COLORS = [
    "#e30613", "#f07832", "#f2bd38", "#84bd41", "#27a78e",
    "#2695b8", "#4779d0", "#7656c7", "#b34ca6", "#d84f72",
    "#9a6b42", "#6f8a9e", "#4caa72", "#c18b35", "#5880a8",
    "#e17a54", "#4c9b97", "#9677be", "#829e3b", "#cf647f",
]


def _dashboard_matriculas_filtradas(request):
    filtros = {
        "inicio": request.GET.get("inicio", "").strip(),
        "fim": request.GET.get("fim", "").strip(),
        "curso": request.GET.get("curso", "").strip(),
        "status": request.GET.get("status", "").strip(),
        "municipio": request.GET.get("municipio", "").strip(),
    }
    erros = []
    qs = Matricula.objects.select_related("aluno", "curso")
    data_inicio = parse_date(filtros["inicio"]) if filtros["inicio"] else None
    data_fim = parse_date(filtros["fim"]) if filtros["fim"] else None
    if filtros["inicio"] and not data_inicio:
        erros.append("Data inicial inválida.")
    if filtros["fim"] and not data_fim:
        erros.append("Data final inválida.")
    if data_inicio and data_fim and data_inicio > data_fim:
        erros.append("A data inicial precisa ser anterior à data final.")
        data_inicio = data_fim = None
    if data_inicio:
        qs = qs.filter(data_matricula__date__gte=data_inicio)
    if data_fim:
        qs = qs.filter(data_matricula__date__lte=data_fim)
    if filtros["curso"]:
        try:
            curso_id = int(filtros["curso"])
        except ValueError:
            erros.append("Curso inválido.")
        else:
            if Curso.objects.filter(pk=curso_id).exists():
                qs = qs.filter(curso_id=curso_id)
            else:
                erros.append("Curso não encontrado.")
    if filtros["status"]:
        if filtros["status"] in Matricula.Status.values:
            qs = qs.filter(status=filtros["status"])
        else:
            erros.append("Status inválido.")
    if filtros["municipio"]:
        if filtros["municipio"] in Aluno.MunicipioRMC.values:
            qs = qs.filter(aluno__municipio=filtros["municipio"])
        else:
            erros.append("Município inválido.")
    return qs.annotate(
        total_frequencias=Count("frequencias", filter=Q(frequencias__presente__isnull=False), distinct=True),
        frequencias_presentes=Count("frequencias", filter=Q(frequencias__presente=True), distinct=True),
    ), filtros, erros


def dashboard(request):
    matriculas, filtros, erros = _dashboard_matriculas_filtradas(request)
    total_matriculas = matriculas.count()
    matriculas_ativas = matriculas.filter(status=Matricula.Status.ATIVA).count()
    matriculas_concluidas = list(matriculas.filter(status=Matricula.Status.CONCLUIDA))
    aprovadas = sum(m.presenca_minima_atingida for m in matriculas_concluidas)
    reprovadas = len(matriculas_concluidas) - aprovadas
    contagem_cursos = {
        item["curso_id"]: item["total"]
        for item in matriculas.values("curso_id").annotate(total=Count("id"))
    }
    cursos_queryset = Curso.objects.all()
    if filtros["curso"].isdigit():
        cursos_queryset = cursos_queryset.filter(pk=filtros["curso"])
    cursos_com_matriculas = list(cursos_queryset.order_by("nome"))
    for curso in cursos_com_matriculas:
        curso.total_matriculas = contagem_cursos.get(curso.pk, 0)
    maior_numero_matriculas = max(
        (curso.total_matriculas for curso in cursos_com_matriculas), default=0
    )
    for curso in cursos_com_matriculas:
        curso.percentual_matriculas = round(
            curso.total_matriculas / maior_numero_matriculas * 100
        ) if maior_numero_matriculas else 0
    tem_filtro_relacional = any(filtros.values())
    alunos_queryset = Aluno.objects.all()
    if tem_filtro_relacional:
        alunos_queryset = alunos_queryset.filter(matriculas__in=matriculas.values("pk")).distinct()
    if filtros["municipio"] in Aluno.MunicipioRMC.values:
        alunos_queryset = alunos_queryset.filter(municipio=filtros["municipio"])
    totais_por_municipio = {
        item["municipio"]: item["total"]
        for item in alunos_queryset.values("municipio").annotate(total=Count("id", distinct=True))
    }
    municipios_mapa = []
    alunos_por_municipio = {}
    for aluno in alunos_queryset.only("nome", "municipio").order_by("nome"):
        alunos_por_municipio.setdefault(aluno.municipio, []).append(aluno.nome)
    faixas_pizza = []
    cursor_graus = 0.0
    total_alunos_rmc = sum(totais_por_municipio.values())
    for indice, (municipio, nome) in enumerate(Aluno.MunicipioRMC.choices):
        x, y = RMC_MAP_POSITIONS[municipio]
        latitude, longitude = RMC_CENTERS[municipio]
        total_municipio = totais_por_municipio.get(municipio, 0)
        percentual = total_municipio / total_alunos_rmc * 100 if total_alunos_rmc else 0
        proximo_grau = cursor_graus + percentual * 3.6
        cor = RMC_CHART_COLORS[indice % len(RMC_CHART_COLORS)]
        faixas_pizza.append(f"{cor} {cursor_graus:.2f}deg {proximo_grau:.2f}deg")
        cursor_graus = proximo_grau
        municipios_mapa.append({
            "codigo": municipio,
            "nome": nome,
            "total": total_municipio,
            "percentual": round(percentual, 1),
            "cor": cor,
            "x": x,
            "y": y,
            "latitude": latitude,
            "longitude": longitude,
            "alunos": alunos_por_municipio.get(municipio, []),
        })
    pizza_regional = (
        f"conic-gradient({', '.join(faixas_pizza)})"
        if total_alunos_rmc else "conic-gradient(#748096 0deg 360deg)"
    )

    return render(request, "academico/dashboard.html", {
        "total_alunos": alunos_queryset.count(),
        "total_cursos": Curso.objects.count(),
        "cursos_ativos": Curso.objects.filter(ativo=True).count(),
        "total_matriculas": total_matriculas,
        "matriculas_ativas": matriculas_ativas,
        "matriculas_concluidas": len(matriculas_concluidas),
        "aprovadas": aprovadas,
        "reprovadas": reprovadas,
        "taxa_aprovacao": round(aprovadas / (aprovadas + reprovadas) * 100)
        if aprovadas + reprovadas else 0,
        "cursos_com_matriculas": cursos_com_matriculas,
        "municipios_mapa": municipios_mapa,
        "matriculas_canceladas": matriculas.filter(status=Matricula.Status.CANCELADA).count(),
        "total_alunos_rmc": total_alunos_rmc,
        "pizza_regional": pizza_regional,
        "ultimas_matriculas": matriculas.order_by("-data_matricula")[:5],
        "filtros": filtros,
        "filtros_erro": " ".join(erros),
        "cursos_filtro": Curso.objects.order_by("nome"),
        "status_choices": Matricula.Status.choices,
        "municipio_choices": Aluno.MunicipioRMC.choices,
    })


def dashboard_exportar(request):
    matriculas, _, erros = _dashboard_matriculas_filtradas(request)
    if erros:
        return HttpResponseBadRequest("Não foi possível gerar o relatório: " + " ".join(erros))
    workbook = Workbook()
    planilha = workbook.active
    planilha.title = "Matrículas"
    planilha.append([
        "Aluno", "Código do aluno", "Município", "Curso", "Status",
        "Data da matrícula", "Aulas registradas", "Presenças", "% de presença",
        "Atingiu 75%",
    ])
    for celula in planilha[1]:
        celula.font = Font(bold=True, color="FFFFFF")
        celula.fill = PatternFill("solid", fgColor="123A5A")
    for matricula in matriculas.order_by("aluno__nome", "curso__nome"):
        total = matricula.total_frequencias
        presentes = matricula.frequencias_presentes
        percentual = matricula.percentual_presenca
        planilha.append([
            matricula.aluno.nome,
            matricula.aluno.codigo_matricula,
            matricula.aluno.get_municipio_display(),
            matricula.curso.nome,
            matricula.get_status_display(),
            matricula.data_matricula.date(),
            total,
            presentes,
            percentual / 100 if percentual is not None else None,
            "Sim" if matricula.presenca_minima_atingida else "Não",
        ])
    planilha.freeze_panes = "A2"
    planilha.auto_filter.ref = planilha.dimensions
    larguras = [28, 18, 24, 30, 18, 20, 18, 14, 16, 16]
    for coluna, largura in enumerate(larguras, start=1):
        planilha.column_dimensions[get_column_letter(coluna)].width = largura
    for linha in planilha.iter_rows(min_row=2, min_col=9, max_col=9):
        linha[0].number_format = "0.0%"
    arquivo = BytesIO()
    workbook.save(arquivo)
    response = HttpResponse(
        arquivo.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = 'attachment; filename="relatorio_academico.xlsx"'
    return response


def frequencias_lista(request):
    aulas = Aula.objects.select_related("curso").annotate(
        total_chamada=Count("presencas"),
        marcadas=Count("presencas", filter=Q(presencas__presente__isnull=False)),
    )
    return render(request, "academico/frequencias_lista.html", {
        "cursos": Curso.objects.order_by("nome"),
        "aulas": aulas,
        "hoje": timezone.localdate(),
    })


@require_POST
def frequencia_nova(request):
    curso = get_object_or_404(Curso, pk=request.POST.get("curso"))
    data = parse_date(request.POST.get("data", ""))
    conteudo = request.POST.get("conteudo", "").strip()
    if not data:
        messages.error(request, "Informe uma data válida para a aula.")
        return redirect("frequencias_lista")
    matriculas_ativas = Matricula.objects.filter(curso=curso, status=Matricula.Status.ATIVA)
    if not matriculas_ativas.exists():
        messages.error(request, "Este curso não possui matrículas ativas para chamada.")
        return redirect("frequencias_lista")
    aula, criada = Aula.objects.get_or_create(curso=curso, data=data, defaults={"conteudo": conteudo})
    if criada:
        Presenca.objects.bulk_create([
            Presenca(matricula=matricula, aula=aula)
            for matricula in matriculas_ativas.only("id")
        ])
    messages.success(request, "Aula criada. Marque os alunos presentes na chamada.")
    return redirect("frequencia_chamada", pk=aula.pk)


def frequencia_chamada(request, pk):
    aula = get_object_or_404(Aula.objects.select_related("curso"), pk=pk)
    chamada = list(aula.presencas.select_related("matricula__aluno").order_by("matricula__aluno__nome"))
    if request.method == "POST":
        try:
            presentes = {int(valor) for valor in request.POST.getlist("presentes")}
        except ValueError:
            messages.error(request, "A lista de presença contém um identificador inválido.")
            return redirect("frequencia_chamada", pk=aula.pk)
        matriculas_chamada = {registro.matricula_id for registro in chamada}
        if presentes - matriculas_chamada:
            messages.error(request, "A lista enviada contém aluno que não pertence a esta chamada.")
            return redirect("frequencia_chamada", pk=aula.pk)
        for registro in chamada:
            registro.presente = registro.matricula_id in presentes
        Presenca.objects.bulk_update(chamada, ["presente"])
        messages.success(request, "Chamada salva. Alunos desmarcados foram registrados como falta.")
        return redirect("frequencia_chamada", pk=aula.pk)
    return render(request, "academico/frequencia_chamada.html", {
        "aula": aula,
        "chamada": chamada,
        "marcadas": sum(registro.presente is not None for registro in chamada),
    })


def alunos_lista(request):
    busca = request.GET.get("busca", "").strip()
    qs = Aluno.objects.all()
    if busca:
        qs = qs.filter(nome__icontains=busca)
    pagina = Paginator(qs, 10).get_page(request.GET.get("page"))
    return render(request, "academico/alunos_lista.html", {"pagina": pagina, "busca": busca})


def aluno_form(request, pk=None):
    obj = get_object_or_404(Aluno, pk=pk) if pk else None
    form = AlunoForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        try:
            aluno = form.save()
        except IntegrityError:
            form.add_error("email", "Este e-mail já está cadastrado.")
        else:
            messages.success(request, f"Aluno {aluno.nome} salvo com sucesso.")
            return redirect("alunos_lista")
    return render(request, "academico/form.html", {"form": form, "titulo": "Editar aluno" if obj else "Novo aluno", "voltar": "alunos_lista"})


@require_POST
def aluno_excluir(request, pk):
    aluno = get_object_or_404(Aluno, pk=pk)
    try:
        excluir_aluno(aluno)
    except Conflito as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, "Aluno excluído.")
    return redirect("alunos_lista")


def cursos_lista(request):
    ativo = request.GET.get("ativo", "")
    categoria = request.GET.get("categoria", "")
    qs = Curso.objects.all()
    if ativo in ("true", "false"):
        qs = qs.filter(ativo=(ativo == "true"))
    if categoria in Curso.Categoria.values:
        qs = qs.filter(categoria=categoria)
    pagina = Paginator(qs, 10).get_page(request.GET.get("page"))
    return render(request, "academico/cursos_lista.html", {"pagina": pagina, "ativo": ativo, "categoria": categoria, "categorias": Curso.Categoria.choices})


def curso_form(request, pk=None):
    obj = get_object_or_404(Curso, pk=pk) if pk else None
    form = CursoForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        try:
            curso = form.save()
        except IntegrityError:
            form.add_error("nome", "Já existe um curso com este nome.")
        else:
            messages.success(request, f"Curso {curso.nome} salvo com sucesso.")
            return redirect("cursos_lista")
    return render(request, "academico/form.html", {"form": form, "titulo": "Editar curso" if obj else "Novo curso", "voltar": "cursos_lista"})


@require_POST
def curso_excluir(request, pk):
    curso = get_object_or_404(Curso, pk=pk)
    try:
        excluir_curso(curso)
    except Conflito as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, "Curso excluído.")
    return redirect("cursos_lista")


def matriculas_lista(request):
    status = request.GET.get("status", "")
    qs = Matricula.objects.select_related("aluno", "curso").annotate(
        total_frequencias=Count("frequencias", filter=Q(frequencias__presente__isnull=False), distinct=True),
        frequencias_presentes=Count("frequencias", filter=Q(frequencias__presente=True), distinct=True),
    )
    if status in Matricula.Status.values:
        qs = qs.filter(status=status)
    pagina = Paginator(qs, 10).get_page(request.GET.get("page"))
    return render(request, "academico/matriculas_lista.html", {"pagina": pagina, "status": status, "status_choices": Matricula.Status.choices})


def matricula_nova(request):
    form = MatriculaForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            matricular(form.cleaned_data["aluno"], form.cleaned_data["curso"])
        except Conflito as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(request, "Matrícula criada com sucesso.")
            return redirect("matriculas_lista")
    return render(request, "academico/form.html", {"form": form, "titulo": "Nova matrícula", "voltar": "matriculas_lista"})


@require_POST
def matricula_status(request, pk):
    matricula = get_object_or_404(Matricula, pk=pk)
    status = request.POST.get("status")
    if status not in Matricula.Status.values:
        messages.error(request, "Status inválido.")
    else:
        matricula.status = status
        matricula.save(update_fields=["status"])
        messages.success(request, "Status da matrícula atualizado.")
    return redirect("matriculas_lista")


@require_POST
def matricula_presenca(request, pk):
    get_object_or_404(Matricula, pk=pk)
    messages.info(request, "A presença é calculada automaticamente pelas chamadas. Registre as aulas na tela Frequência.")
    return redirect("matriculas_lista")


@require_POST
def matricula_excluir(request, pk):
    get_object_or_404(Matricula, pk=pk).delete()
    messages.success(request, "Matrícula removida.")
    return redirect("matriculas_lista")


def matricula_certificado(request, pk):
    matricula = get_object_or_404(
        Matricula.objects.select_related("aluno", "curso"),
        pk=pk,
        status=Matricula.Status.CONCLUIDA,
    )
    if not matricula.presenca_minima_atingida:
        raise Http404("Certificado disponível somente para concluintes com ao menos 75% de presença registrada.")
    url_consulta = request.build_absolute_uri(reverse(
        "certificado_validar", kwargs={"codigo": matricula.codigo_verificacao},
    ))
    qr = qrcode.make(url_consulta, image_factory=qrcode.image.svg.SvgPathImage, box_size=7, border=3)
    arquivo_qr = BytesIO()
    qr.save(arquivo_qr)
    qr_data_uri = "data:image/svg+xml;base64," + base64.b64encode(arquivo_qr.getvalue()).decode("ascii")
    return render(request, "academico/certificado.html", {
        "matricula": matricula,
        "topicos": [linha.strip() for linha in matricula.curso.conteudo_programatico.splitlines() if linha.strip()],
        "certificado_codigo": f"CERT-{matricula.pk:06d}",
        "qr_data_uri": qr_data_uri,
        "url_consulta": url_consulta,
    })


def certificado_validar(request, codigo):
    matricula = get_object_or_404(
        Matricula.objects.select_related("aluno", "curso"),
        codigo_verificacao=codigo,
        status=Matricula.Status.CONCLUIDA,
    )
    if not matricula.presenca_minima_atingida:
        raise Http404("Certificado não aprovado: presença mínima de 75% não atingida.")
    return render(request, "academico/verificar_certificado.html", {"matricula": matricula})


def aluno_cursos(request, pk):
    aluno = get_object_or_404(Aluno, pk=pk)
    matriculas = aluno.matriculas.select_related("curso")
    return render(request, "academico/relacao.html", {"titulo": f"Cursos de {aluno.nome}", "itens": matriculas, "tipo": "cursos"})


def aluno_mapa(request, pk):
    aluno = get_object_or_404(Aluno, pk=pk)
    if not aluno.endereco.strip():
        messages.warning(request, "Cadastre o endereço do aluno antes de abrir o mapa.")
        return redirect("alunos_lista")
    destino = "https://www.google.com/maps/search/?api=1&query=" + quote_plus(aluno.endereco)
    return HttpResponseRedirect(destino)


def curso_alunos(request, pk):
    curso = get_object_or_404(Curso, pk=pk)
    matriculas = curso.matriculas.select_related("aluno")
    return render(request, "academico/relacao.html", {"titulo": f"Alunos de {curso.nome}", "itens": matriculas, "tipo": "alunos"})
