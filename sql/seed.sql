PRAGMA foreign_keys = ON;
INSERT OR IGNORE INTO alunos (id, nome, email, codigo_matricula, data_cadastro)
VALUES (1, 'Ana Souza', 'ana@example.com', '2026000001', CURRENT_TIMESTAMP),
       (2, 'Bruno Lima', 'bruno@example.com', '2026000002', CURRENT_TIMESTAMP);
INSERT OR IGNORE INTO cursos (id, nome, descricao, carga_horaria, ativo)
VALUES (1, 'Python Básico', 'Fundamentos da linguagem Python.', 40, 1),
       (2, 'Banco de Dados', 'Modelagem e SQL.', 32, 1);
INSERT OR IGNORE INTO matriculas (id, aluno_id, curso_id, data_matricula, status)
VALUES (1, 1, 1, CURRENT_TIMESTAMP, 'ATIVA');
