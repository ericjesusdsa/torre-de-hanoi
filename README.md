# Torre de Hanói Educacional

## Sobre o Projeto

Este projeto foi desenvolvido como parte da disciplina **Desenvolvimento e Artefato Tecnológico**, ministrada pela professora **Adria**, da **Universidade Federal Rural do Rio de Janeiro (UFRRJ)**.

O objetivo é construir uma versão digital da **Torre de Hanói** para ser apresentada em escolas e outras instituições, promovendo a divulgação da **Ciência da Computação** de forma interativa e acessível.

## Objetivos

- Divulgar conceitos da Ciência da Computação para a comunidade.
- Demonstrar o funcionamento de algoritmos e raciocínio lógico.
- Incentivar o interesse pela área de tecnologia e programação.
- Apoiar ações de extensão universitária da UFRRJ.

## Sobre a Torre de Hanói

A Torre de Hanói é um quebra-cabeça matemático composto por três hastes e vários discos de tamanhos diferentes. O objetivo é mover todos os discos de uma haste para outra, seguindo as regras:

1. Apenas um disco pode ser movido por vez.
2. Um disco maior nunca pode ficar sobre um disco menor.
3. Somente o disco do topo de uma haste pode ser movido.

Esse problema é amplamente utilizado para ensinar conceitos de algoritmos, recursão e resolução de problemas.

## Tecnologias Utilizadas

- Linguagem Python
- Git e GitHub

## Equipe

Projeto desenvolvido pelos alunos da disciplina **Desenvolvimento e Artefato Tecnológico** da **Universidade Federal Rural do Rio de Janeiro (UFRRJ)**.

## Etapa 2 — melhorias

- Tutorial interativo com dois discos, separado das partidas registradas.
- Interface com destaque de seleção, métricas e mensagens.
- Efeitos de clique e movimento sintetizados em memória, com botão de som.
- Histórico e recordes por dificuldade persistidos em SQLite.
- O banco `dados/resultados.db` é criado automaticamente. Cada vitória normal é registrada com quantidade de discos, movimentos, mínimo ideal, tempo e data UTC. O tutorial não é registrado. A exclusão do histórico exige dois cliques. Não é necessário instalar SQLite separadamente.

Execute `pip install -r requirements.txt` e `python main.py`.
