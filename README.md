# Academia — gestão acadêmica

Aplicação web completa para gerenciar alunos, cursos e matrículas. Feita com Django, Django REST Framework, SQLite e templates HTML responsivos. A interface web e a API usam as mesmas regras de negócio. Swagger interativo em `/api/docs/`.

## Estrutura

```text
config/                 Configurações, rotas e ASGI/WSGI
academico/              Modelos, regras, telas, API, serializers e seed
academico/migrations/   Migrações do banco
templates/              Interface HTML do painel e formulários
static/app.css          Estilos responsivos
tests/                  Testes de telas, API e regras
manage.py
requirements.txt
```

## Iniciar no Windows

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
py manage.py migrate
py manage.py seed
py manage.py runserver
```

Abra [http://127.0.0.1:8000/](http://127.0.0.1:8000/) para acessar o painel. O banco `db.sqlite3` é criado automaticamente pelas migrações.

## Iniciar no Linux/macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed
python manage.py runserver
```

## Interface

- Painel inicial com estatísticas de alunos por município da RMC, matrículas, aprovação/reprovação, cursos e atividade recente.
- Mapa interativo da RMC: selecione os marcadores ou municípios para ver os alunos e abrir a busca do cadastro. O mapa usa Leaflet, MapLibre GL e OpenFreeMap (sem chave de API); requer internet e exibe os créditos de OpenFreeMap, OpenMapTiles e OpenStreetMap.
- O painel inclui gráfico de pizza com contagem e percentual de alunos por município; clicar em uma região na legenda também seleciona a cidade no mapa.
- Indicadores do painel incluem cursos ativos, matrículas ativas/canceladas/concluídas e taxa de aprovação.
- Filtros do dashboard por data da matrícula, curso, status e município; botão **Exportar Excel** baixa um `.xlsx` com as matrículas do mesmo filtro.
- Frequência por aula: crie a aula com curso e data, marque os presentes (desmarcados são faltas) e acompanhe o percentual acumulado. Aprovação e certificado exigem conclusão do curso e pelo menos 75% de presença registrada.
- Alunos: cadastro, edição, exclusão protegida, busca por nome, paginação e cursos relacionados.
- Cursos: cadastro, edição, exclusão protegida, filtro por ativo e alunos relacionados.
- Matrículas: criação, listagem, filtro de status, mudança de status e exclusão.
- Frequência: histórico de aulas e chamada por aluno, com cálculo automático da presença mínima.
- Layout adaptável a telas menores; os formulários usam proteção CSRF do Django.

## Cadastros ampliados

- Alunos agora têm CPF (opcional, validado e único), endereço e município da Região Metropolitana de Campinas (RMC). O CPF aparece mascarado na lista.
- O botão **Ver no Google Maps** abre o endereço somente após clique; o endereço é enviado ao Google Maps nesse momento.
- Cursos têm abas por Tecnologia, Indústria e Gestão, além de professor responsável e horário da turma.
- O seed idempotente oferece perfis fictícios distribuídos pelos 20 municípios da RMC, com metas desiguais para a simulação (ex.: Campinas 10, Sumaré 7, Americana 5); também cria cursos em diferentes áreas, professores, horários e matrículas com status e presença variados. Os novos endereços são referências de centro municipal para simulação e não representam residências; CPFs não são pré-preenchidos. O seed preserva os cadastros não demonstrativos já existentes.
- Para demonstração, o seed cria oito chamadas e presenças fictícias por matrícula de demonstração. Em cadastros reais, registre as chamadas para que o percentual e a aprovação reflitam as aulas ministradas.
- Os cabeçalhos das páginas usam a foto de oficina SENAI anexada ao projeto.
- Novos endpoints/campos continuam documentados no Swagger.

- Exemplo de aluno: `{"nome":"Ana Souza","email":"ana@example.com","cpf":"52998224725","endereco":"Rua Pastor Cícero Canuto de Lima, 71, São Bernardo, Campinas/SP","municipio":"CAMPINAS"}`.
- Exemplo de curso: `{"nome":"Desenvolvimento Web","carga_horaria":60,"categoria":"TECNOLOGIA","professor_responsavel":"Camila Santos","horario_turma":"Seg/Qua · 19h às 22h"}`.
- Filtro de área da API: `/api/cursos/?categoria=TECNOLOGIA` (valores: `TECNOLOGIA`, `INDUSTRIA`, `GESTAO`).

## API REST

- Swagger UI: `GET /api/docs/`
- OpenAPI JSON: `GET /api/schema/`
- Paginação: `?page=1&page_size=20` (máximo 100).
- Busca de aluno: `?busca=ana`.
- Filtro de cursos: `?ativo=true` ou `?ativo=false`.
- Matrículas: filtros opcionais `?status=ATIVA`, `?aluno=1`, `?curso=1`.
- CRUD de alunos e cursos: `GET`, `POST`, `GET /{id}/`, `PUT/PATCH /{id}/`, `DELETE /{id}/`.
- CRUD de matrículas: `GET`, `POST`, `GET /{id}/`, `PATCH /{id}/`, `DELETE /{id}/`.
- Consultas: `/api/alunos/{id}/cursos/` e `/api/cursos/{id}/alunos/`.

### Exemplos curl

```bash
# Alunos: criar, listar/buscar, buscar por id, editar e excluir
curl -X POST http://127.0.0.1:8000/api/alunos/ -H 'Content-Type: application/json' -d '{"nome":"Ana Souza","email":"ana@example.com"}'
curl 'http://127.0.0.1:8000/api/alunos/?page=1&page_size=10&busca=Ana'
curl http://127.0.0.1:8000/api/alunos/1/
curl -X PATCH http://127.0.0.1:8000/api/alunos/1/ -H 'Content-Type: application/json' -d '{"nome":"Ana S."}'
curl -X DELETE http://127.0.0.1:8000/api/alunos/1/

# Cursos: criar, listar por status, buscar, editar e excluir
curl -X POST http://127.0.0.1:8000/api/cursos/ -H 'Content-Type: application/json' -d '{"nome":"Python Básico","descricao":"Fundamentos","carga_horaria":40,"ativo":true}'
curl 'http://127.0.0.1:8000/api/cursos/?ativo=true&page=1&page_size=10'
curl http://127.0.0.1:8000/api/cursos/1/
curl -X PATCH http://127.0.0.1:8000/api/cursos/1/ -H 'Content-Type: application/json' -d '{"carga_horaria":48}'
curl -X DELETE http://127.0.0.1:8000/api/cursos/1/

# Matrículas: criar, listar, buscar, mudar status e excluir
curl -X POST http://127.0.0.1:8000/api/matriculas/ -H 'Content-Type: application/json' -d '{"aluno_id":1,"curso_id":1}'
curl 'http://127.0.0.1:8000/api/matriculas/?status=ATIVA&page=1&page_size=10'
curl http://127.0.0.1:8000/api/matriculas/1/
curl -X PATCH http://127.0.0.1:8000/api/matriculas/1/ -H 'Content-Type: application/json' -d '{"status":"CONCLUIDA"}'
curl -X DELETE http://127.0.0.1:8000/api/matriculas/1/

# Consultas de relacionamento
curl http://127.0.0.1:8000/api/alunos/1/cursos/
curl http://127.0.0.1:8000/api/cursos/1/alunos/
```

Criação retorna `201`; consultas e atualizações, `200`; exclusões, `204`; dados inválidos, `400`; recurso ausente, `404`; conflito de unicidade ou regra de negócio, `409`.

## Regras

- Código do aluno: ano local mais sequência de seis dígitos; gerado pelo servidor e somente leitura na API.
- E-mail de aluno e nome de curso são únicos.
- Carga horária deve ser positiva.
- A presença é calculada pelas chamadas (`Aula` + `Presenca`); apenas registros marcados como presente ou falta entram no denominador. Matrículas concluídas com percentual igual ou superior a 75% são aprovadas. A API retorna `percentual_presenca` e `presenca_minima_atingida` como campos somente leitura.
- Somente matrículas concluídas e aprovadas podem abrir ou validar um certificado.
- Curso inativo não aceita novas matrículas.
- O par aluno/curso é único, mesmo após cancelamento/conclusão, para preservar o histórico sem matrícula duplicada.
- Exclusão de aluno/curso com matrícula ativa ou histórico retorna `409`; matrículas ficam preservadas até remoção explícita.
- Cursos possuem conteúdo programático editável, usado no certificado de conclusão.
- Ao alterar uma matrícula para `CONCLUIDA`, a data de conclusão é registrada automaticamente. A tela de matrículas apresenta o link `Certificado` somente para matrículas concluídas.
- O certificado tem frente e verso em papel A4 retrato. Na impressão, use frente e verso com virada pela borda longa. O verso contém o conteúdo programático, QR code de consulta pública e campos de assinatura nessa ordem.
- O QR code é gerado localmente com a biblioteca `qrcode` e aponta para uma consulta pública que valida um identificador aleatório da matrícula concluída. O número visível do documento usa o identificador da matrícula (`CERT-000001`).

## Seed e testes

O seed pode ser repetido sem duplicar os dados:

```bash
python manage.py seed
```

Execute os testes automatizados com:

```bash
python manage.py test
```

## Diagrama ER

```mermaid
erDiagram
    ALUNO ||--o{ MATRICULA : realiza
    CURSO ||--o{ MATRICULA : recebe
    ALUNO {
      int id PK
      string nome
      string email UK
      string cpf UK
      string endereco
      string codigo_matricula UK
      datetime data_cadastro
    }
    CURSO {
      int id PK
      string nome UK
      string descricao
      int carga_horaria
      string categoria
      string professor_responsavel
      string horario_turma
      text conteudo_programatico
      boolean ativo
    }
    MATRICULA {
      int id PK
      int aluno_id FK
      int curso_id FK
      datetime data_matricula
      date data_conclusao
      string codigo_verificacao UK
      string status
      float percentual_presenca "calculado"
    }
    CURSO ||--o{ AULA : agenda
    AULA ||--o{ PRESENCA : registra
    MATRICULA ||--o{ PRESENCA : recebe
    AULA {
      int id PK
      int curso_id FK
      date data
      string conteudo
    }
    PRESENCA {
      int id PK
      int aula_id FK
      int matricula_id FK
      boolean presente "null = chamada pendente"
    }
```
