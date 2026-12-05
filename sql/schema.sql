PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS alunos (
    id INTEGER PRIMARY KEY,
    nome VARCHAR(150) NOT NULL,
    email VARCHAR(254) NOT NULL UNIQUE,
    codigo_matricula VARCHAR(10) NOT NULL UNIQUE,
    data_cadastro DATETIME NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_alunos_nome ON alunos(nome);
CREATE INDEX IF NOT EXISTS ix_alunos_email ON alunos(email);
CREATE INDEX IF NOT EXISTS ix_alunos_codigo_matricula ON alunos(codigo_matricula);

CREATE TABLE IF NOT EXISTS cursos (
    id INTEGER PRIMARY KEY,
    nome VARCHAR(150) NOT NULL UNIQUE,
    descricao VARCHAR(1000),
    carga_horaria INTEGER NOT NULL CHECK (carga_horaria > 0),
    ativo BOOLEAN NOT NULL DEFAULT 1
);
CREATE INDEX IF NOT EXISTS ix_cursos_nome ON cursos(nome);

CREATE TABLE IF NOT EXISTS matriculas (
    id INTEGER PRIMARY KEY,
    aluno_id INTEGER NOT NULL REFERENCES alunos(id) ON DELETE RESTRICT,
    curso_id INTEGER NOT NULL REFERENCES cursos(id) ON DELETE RESTRICT,
    data_matricula DATETIME NOT NULL,
    status VARCHAR(9) NOT NULL DEFAULT 'ATIVA' CHECK (status IN ('ATIVA', 'CANCELADA', 'CONCLUIDA')),
    CONSTRAINT uq_matricula_aluno_curso UNIQUE (aluno_id, curso_id)
);
CREATE INDEX IF NOT EXISTS ix_matriculas_aluno_id ON matriculas(aluno_id);
CREATE INDEX IF NOT EXISTS ix_matriculas_curso_id ON matriculas(curso_id);
CREATE INDEX IF NOT EXISTS ix_matriculas_status ON matriculas(status);
