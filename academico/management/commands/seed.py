from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta

from academico.models import Aluno, Aula, Curso, Matricula, Presenca


class Command(BaseCommand):
    help = "Cria registros fictícios de demonstração sem substituir dados existentes."

    def handle(self, *args, **options):
        alunos = [
            ("Ana Souza", "ana@example.com", "CAMPINAS", "Rua Pastor Cícero Canuto de Lima, 71, São Bernardo, Campinas/SP"),
            ("Bruno Lima", "bruno@example.com", "AMERICANA", "Avenida Brasil, 85, Centro, Americana/SP"),
            ("Carla Rodrigues", "carla@example.com", "HORTOLANDIA", "Rua Professora Celina Franceschini Bueno, 100, Hortolândia/SP"),
            ("Diego Ferreira", "diego@example.com", "SUMARE", "Rua Dom Barreto, 1303, Centro, Sumaré/SP"),
            ("Elaine Costa", "elaine@example.com", "INDAIATUBA", "Avenida Engenheiro Fábio Roberto Barnabé, 2800, Indaiatuba/SP"),
            ("Felipe Nunes", "felipe@example.com", "VALINHOS", "Rua Antônio Carlos, 301, Centro, Valinhos/SP"),
            ("Gabriela Oliveira", "gabriela@example.com", "PAULINIA", "Avenida Prefeito José Lozano Araújo, 1551, Paulínia/SP"),
            ("Henrique Alves", "henrique@example.com", "CAMPINAS", "Avenida Heitor Penteado, 1671, Parque Taquaral, Campinas/SP"),
            ("Isabela Martins", "isabela@example.com", "ARTUR_NOGUEIRA", "Centro, Artur Nogueira/SP (referência municipal)"),
            ("João Pedro Costa", "joao.costa@example.com", "COSMOPOLIS", "Centro, Cosmópolis/SP (referência municipal)"),
            ("Larissa Mendes", "larissa.mendes@example.com", "ENGENHEIRO_COELHO", "Centro, Engenheiro Coelho/SP (referência municipal)"),
            ("Mateus Ribeiro", "mateus.ribeiro@example.com", "HOLAMBRA", "Centro, Holambra/SP (referência municipal)"),
            ("Natália Barros", "natalia.barros@example.com", "ITATIBA", "Centro, Itatiba/SP (referência municipal)"),
            ("Otávio Fernandes", "otavio.fernandes@example.com", "JAGUARIUNA", "Centro, Jaguariúna/SP (referência municipal)"),
            ("Paula Nascimento", "paula.nascimento@example.com", "MONTE_MOR", "Centro, Monte Mor/SP (referência municipal)"),
            ("Rafael Carvalho", "rafael.carvalho@example.com", "MORUNGABA", "Centro, Morungaba/SP (referência municipal)"),
            ("Sofia Almeida", "sofia.almeida@example.com", "NOVA_ODESSA", "Centro, Nova Odessa/SP (referência municipal)"),
            ("Tiago Rocha", "tiago.rocha@example.com", "PEDREIRA", "Centro, Pedreira/SP (referência municipal)"),
            ("Valentina Silva", "valentina.silva@example.com", "SANTA_BARBARA_DOESTE", "Centro, Santa Bárbara d'Oeste/SP (referência municipal)"),
            ("Wesley Santos", "wesley.santos@example.com", "SANTO_ANTONIO_DE_POSSE", "Centro, Santo Antônio de Posse/SP (referência municipal)"),
            ("Yasmin Oliveira", "yasmin.oliveira@example.com", "VINHEDO", "Centro, Vinhedo/SP (referência municipal)"),
        ]
        alunos_criados = []
        for nome, email, municipio, endereco in alunos:
            aluno, criado = Aluno.objects.get_or_create(
                email=email,
                defaults={"nome": nome, "municipio": municipio, "endereco": endereco},
            )
            if not criado and (aluno.endereco != endereco or aluno.municipio != municipio):
                aluno.endereco = endereco
                aluno.municipio = municipio
                aluno.save(update_fields=["endereco", "municipio"])
            alunos_criados.append(aluno)

        # Alvos da simulação: volumes diferentes para destacar a distribuição
        # regional. O comando só acrescenta perfis quando a cidade está abaixo
        # do alvo e nunca remove nem altera os demais cadastros.
        alunos_por_regiao = {
            "AMERICANA": 5, "ARTUR_NOGUEIRA": 2, "CAMPINAS": 10,
            "COSMOPOLIS": 2, "ENGENHEIRO_COELHO": 2, "HOLAMBRA": 2,
            "HORTOLANDIA": 4, "INDAIATUBA": 3, "ITATIBA": 2,
            "JAGUARIUNA": 2, "MONTE_MOR": 2, "MORUNGABA": 2,
            "NOVA_ODESSA": 2, "PAULINIA": 4, "PEDREIRA": 2,
            "SANTA_BARBARA_DOESTE": 2, "SANTO_ANTONIO_DE_POSSE": 2,
            "SUMARE": 7, "VALINHOS": 3, "VINHEDO": 2,
        }
        nomes_municipios = dict(Aluno.MunicipioRMC.choices)
        for municipio, alvo in alunos_por_regiao.items():
            cadastrados = Aluno.objects.filter(municipio=municipio).count()
            sequencia = 1
            while cadastrados < alvo:
                email = f"aluno.rmc.{municipio.lower()}.{sequencia:02d}@example.com"
                nome_municipio = nomes_municipios[municipio]
                aluno, criado = Aluno.objects.get_or_create(
                    email=email,
                    defaults={
                        "nome": f"Aluno {nome_municipio} {sequencia:02d}",
                        "municipio": municipio,
                        "endereco": f"Centro, {nome_municipio}/SP (referência municipal)",
                    },
                )
                sequencia += 1
                if aluno.municipio != municipio:
                    continue
                alunos_criados.append(aluno)
                if criado:
                    cadastrados += 1
        ids_alunos_demo = {aluno.pk for aluno in alunos_criados}
        alunos_criados.extend(
            Aluno.objects.filter(email__startswith="aluno.rmc.", municipio__in=alunos_por_regiao)
            .exclude(pk__in=ids_alunos_demo)
        )

        cursos = [
            {"nome": "Python Básico", "descricao": "Lógica de programação e fundamentos de Python.", "carga_horaria": 40, "categoria": Curso.Categoria.TECNOLOGIA, "professor_responsavel": "Mariana Almeida", "horario_turma": "Seg/Qua · 19h às 22h"},
            {"nome": "Banco de Dados", "descricao": "Modelagem, SQL e administração de dados.", "carga_horaria": 32, "categoria": Curso.Categoria.TECNOLOGIA, "professor_responsavel": "Rafael Martins", "horario_turma": "Ter/Qui · 19h às 21h"},
            {"nome": "Desenvolvimento Web", "descricao": "Aplicações web modernas do front-end ao back-end.", "carga_horaria": 60, "categoria": Curso.Categoria.TECNOLOGIA, "professor_responsavel": "Camila Santos", "horario_turma": "Seg/Qua · 18h30 às 22h"},
            {"nome": "Redes de Computadores", "descricao": "Infraestrutura, redes e fundamentos de segurança.", "carga_horaria": 48, "categoria": Curso.Categoria.TECNOLOGIA, "professor_responsavel": "André Ribeiro", "horario_turma": "Ter/Qui · 18h30 às 22h"},
            {"nome": "Programação de Aplicativos", "descricao": "Desenvolvimento de aplicativos e experiência mobile.", "carga_horaria": 48, "categoria": Curso.Categoria.TECNOLOGIA, "professor_responsavel": "Juliana Barros", "horario_turma": "Sábados · 8h às 14h"},
            {"nome": "Automação Industrial", "descricao": "Sensores, controladores e sistemas automatizados.", "carga_horaria": 60, "categoria": Curso.Categoria.INDUSTRIA, "professor_responsavel": "Paulo Mendes", "horario_turma": "Seg/Qua · 18h30 às 22h"},
            {"nome": "Comandos Elétricos", "descricao": "Montagem e interpretação de comandos elétricos.", "carga_horaria": 40, "categoria": Curso.Categoria.INDUSTRIA, "professor_responsavel": "Roberto Lima", "horario_turma": "Ter/Qui · 19h às 22h"},
            {"nome": "Gestão da Produção", "descricao": "Planejamento e melhoria contínua de processos.", "carga_horaria": 32, "categoria": Curso.Categoria.GESTAO, "professor_responsavel": "Patrícia Gomes", "horario_turma": "Sábados · 8h às 12h"},
        ]
        conteudos = {
            "Python Básico": "Algoritmos, variáveis e tipos de dados\nEstruturas condicionais e de repetição\nFunções, módulos e tratamento de erros\nColeções e manipulação de arquivos\nProjeto prático de automação com Python",
            "Banco de Dados": "Modelagem conceitual e relacional\nTabelas, chaves e normalização\nConsultas SQL: SELECT, INSERT, UPDATE e DELETE\nJunções, agregações e subconsultas\nIntegridade, índices e projeto de banco de dados",
            "Desenvolvimento Web": "Fundamentos de HTTP, HTML e CSS\nJavaScript e interação com páginas\nDesenvolvimento de APIs e integração com banco de dados\nAutenticação, validação e segurança básica\nPublicação de uma aplicação web completa",
            "Redes de Computadores": "Modelos OSI e TCP/IP\nEndereçamento IPv4, sub-redes e roteamento\nComutação, redes locais e configuração de equipamentos\nServiços DNS, DHCP e conectividade\nDiagnóstico, boas práticas e segurança de redes",
            "Programação de Aplicativos": "Conceitos de experiência e interfaces mobile\nEstrutura e ciclo de vida de aplicativos\nComponentes, navegação e armazenamento local\nConsumo de APIs e tratamento de dados\nConstrução e apresentação de um aplicativo funcional",
            "Automação Industrial": "Fundamentos de automação e processos industriais\nSensores, atuadores e diagramas de comando\nControladores lógicos programáveis (CLP)\nProgramação e integração de sistemas automatizados\nPráticas de segurança e comissionamento",
            "Comandos Elétricos": "Leitura de diagramas elétricos\nComponentes de comando e proteção\nCircuitos de partida e acionamento de motores\nMontagem, testes e diagnóstico de falhas\nNormas de segurança em instalações elétricas",
            "Gestão da Produção": "Fundamentos e indicadores de produção\nPlanejamento e controle da produção\nMapeamento de processos e identificação de desperdícios\nFerramentas de qualidade e melhoria contínua\nProjeto aplicado de otimização de processo",
        }
        cursos_criados = []
        for dados in cursos:
            dados["conteudo_programatico"] = conteudos[dados["nome"]]
            defaults = {**dados, "ativo": True}
            curso, criado = Curso.objects.get_or_create(nome=dados["nome"], defaults=defaults)
            if not criado:
                alterado = False
                for campo in ("descricao", "professor_responsavel", "horario_turma", "conteudo_programatico"):
                    if not getattr(curso, campo):
                        setattr(curso, campo, dados[campo])
                        alterado = True
                if curso.categoria == Curso.Categoria.TECNOLOGIA and dados["categoria"] != Curso.Categoria.TECNOLOGIA:
                    curso.categoria = dados["categoria"]
                    alterado = True
                if alterado:
                    curso.save()
            cursos_criados.append(curso)

        for curso in Curso.objects.filter(conteudo_programatico=""):
            descricao = curso.descricao.strip() or "conceitos essenciais da área"
            curso.conteudo_programatico = (
                f"Fundamentos de {curso.nome}\n"
                f"Conceitos e ferramentas: {descricao}\n"
                "Procedimentos, boas práticas e segurança\n"
                f"Exercícios e aplicação prática em {curso.nome}\n"
                "Atividade integradora e avaliação de aprendizagem"
            )
            curso.save(update_fields=["conteudo_programatico"])

        # Cada perfil fictício recebe duas matrículas em cursos distintos.
        # Status/presença determinísticos garantem um painel variado e reexecutável.
        for indice_aluno, aluno in enumerate(alunos_criados):
            for tentativa in range(2):
                indice_curso = (indice_aluno + tentativa * 3) % len(cursos_criados)
                indice_resultado = (indice_aluno * 2 + tentativa) % 6
                status = (
                    Matricula.Status.ATIVA,
                    Matricula.Status.CANCELADA,
                    Matricula.Status.CONCLUIDA,
                )[indice_resultado % 3]
                presenca = indice_resultado % 2 == 0
                matricula, criada = Matricula.objects.get_or_create(
                    aluno=aluno,
                    curso=cursos_criados[indice_curso],
                    defaults={
                        "data_matricula": timezone.now(),
                        "status": status,
                    },
                )
                if not criada and matricula.status != status:
                    matricula.status = status
                    matricula.save(update_fields=["status"])

                segunda_atual = timezone.localdate() - timedelta(days=timezone.localdate().weekday())
                if status == Matricula.Status.CONCLUIDA:
                    total_presentes = 7 if presenca else 5
                elif status == Matricula.Status.ATIVA:
                    total_presentes = 3 + ((indice_aluno + tentativa) % 5)
                else:
                    total_presentes = 2 + ((indice_aluno + tentativa) % 4)
                for indice_aula in range(8):
                    data_aula = segunda_atual - timedelta(days=7 * (7 - indice_aula))
                    aula, _ = Aula.objects.get_or_create(
                        curso=cursos_criados[indice_curso],
                        data=data_aula,
                        defaults={"conteudo": f"Aula demonstrativa {indice_aula + 1}"},
                    )
                    presente = indice_aula < total_presentes
                    frequencia, frequencia_criada = Presenca.objects.get_or_create(
                        matricula=matricula,
                        aula=aula,
                        defaults={"presente": presente},
                    )
                    if not frequencia_criada and frequencia.presente != presente:
                        frequencia.presente = presente
                        frequencia.save(update_fields=["presente"])
        self.stdout.write(self.style.SUCCESS("Dados de demonstração criados sem substituir cadastros existentes."))
