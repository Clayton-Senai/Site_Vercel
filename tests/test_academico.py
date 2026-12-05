from django.test import TestCase
from rest_framework.test import APIClient

from academico.models import Aluno, Curso, Matricula


class RegrasAcademicasTests(TestCase):
    def setUp(self):
        self.client_api = APIClient()
        self.aluno = Aluno.objects.create(nome="Maria Silva", email="maria@example.com")
        self.curso = Curso.objects.create(nome="Matemática", carga_horaria=60)

    def test_codigo_e_automatico_e_imutavel(self):
        codigo = self.aluno.codigo_matricula
        self.assertEqual(len(codigo), 10)
        self.aluno.codigo_matricula = "9999999999"
        self.aluno.save()
        self.aluno.refresh_from_db()
        self.assertEqual(self.aluno.codigo_matricula, codigo)

    def test_nao_permite_email_duplicado_ou_invalido(self):
        response = self.client_api.post("/api/alunos/", {"nome": "Outra", "email": "maria@example.com"}, format="json")
        self.assertEqual(response.status_code, 409)
        response = self.client_api.post("/api/alunos/", {"nome": "Inválido", "email": "email-ruim"}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_matricula_unica_e_curso_ativo(self):
        dados = {"aluno_id": self.aluno.id, "curso_id": self.curso.id}
        self.assertEqual(self.client_api.post("/api/matriculas/", dados, format="json").status_code, 201)
        self.assertEqual(self.client_api.post("/api/matriculas/", dados, format="json").status_code, 409)
        inativo = Curso.objects.create(nome="Inativo", carga_horaria=20, ativo=False)
        response = self.client_api.post("/api/matriculas/", {"aluno_id": self.aluno.id, "curso_id": inativo.id}, format="json")
        self.assertEqual(response.status_code, 409)

    def test_exclusao_bloqueada_com_matricula_ativa(self):
        Matricula.objects.create(aluno=self.aluno, curso=self.curso)
        self.assertEqual(self.client_api.delete(f"/api/alunos/{self.aluno.id}/").status_code, 409)
        self.assertEqual(self.client_api.delete(f"/api/cursos/{self.curso.id}/").status_code, 409)

    def test_atualizacao_status_consultas_e_paginacao(self):
        matricula = Matricula.objects.create(aluno=self.aluno, curso=self.curso)
        response = self.client_api.patch(f"/api/matriculas/{matricula.id}/", {"status": "CONCLUIDA"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "CONCLUIDA")
        self.assertEqual(self.client_api.get(f"/api/alunos/{self.aluno.id}/cursos/").status_code, 200)
        self.assertEqual(self.client_api.get(f"/api/cursos/{self.curso.id}/alunos/").status_code, 200)
        response = self.client_api.get("/api/alunos/?busca=Maria&page=1&page_size=1")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

    def test_telas_de_painel_e_listas_abrem(self):
        for path in ["/", "/alunos/", "/cursos/", "/matriculas/"]:
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)

    def test_cpf_endereco_e_link_google_maps(self):
        response = self.client_api.post("/api/alunos/", {
            "nome": "Joana Exemplo", "email": "joana@example.com", "cpf": "529.982.247-25",
            "endereco": "Rua Exemplo, 120, Campinas - SP",
        }, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["cpf"], "52998224725")
        aluno_id = response.data["id"]
        mapa = self.client.get(f"/alunos/{aluno_id}/mapa/")
        self.assertEqual(mapa.status_code, 302)
        self.assertIn("google.com/maps/search", mapa["Location"])
        self.assertIn("Rua+Exemplo", mapa["Location"])

    def test_cpf_invalido_e_duplicado_sao_recusados(self):
        base = {"nome": "Joana", "email": "joana@example.com", "cpf": "11111111111"}
        self.assertEqual(self.client_api.post("/api/alunos/", base, format="json").status_code, 400)
        base["cpf"] = "52998224725"
        self.assertEqual(self.client_api.post("/api/alunos/", base, format="json").status_code, 201)
        base["nome"] = "Joana Dois"
        base["email"] = "joana2@example.com"
        self.assertEqual(self.client_api.post("/api/alunos/", base, format="json").status_code, 409)

    def test_categorias_professor_horario_e_abas_de_cursos(self):
        response = self.client_api.post("/api/cursos/", {
            "nome": "Desenvolvimento Web", "carga_horaria": 60, "categoria": "TECNOLOGIA",
            "professor_responsavel": "Camila Santos", "horario_turma": "Seg/Qua 19h às 22h",
        }, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["professor_responsavel"], "Camila Santos")
        self.assertEqual(self.client_api.get("/api/cursos/?categoria=TECNOLOGIA").status_code, 200)
        tela = self.client.get("/cursos/?categoria=TECNOLOGIA")
        self.assertContains(tela, "Desenvolvimento Web")
        self.assertContains(tela, "Camila Santos")
