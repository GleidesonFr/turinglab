
# TuringLab

Simulador interativo de Máquinas de Turing Determinísticas.

Projeto acadêmico desenvolvido para a disciplina
de Teoria da Computação.

## Sobre o projeto

O TuringLab é um laboratório computacional que permite
definir, validar, executar e visualizar Máquinas de
Turing Determinísticas de uma única fita.

O motor computacional foi implementado manualmente
em Python, sem bibliotecas especializadas em
autômatos ou Teoria da Computação.

A aplicação disponibiliza duas interfaces:

- Interface de linha de comando (CLI).
- Interface web interativa.

## Funcionalidades

- Fita dinâmica expansível em ambas as direções.
- Importação e exportação de máquinas JSON.
- Importação de máquinas JFLAP (.jff).
- Validação formal de máquinas determinísticas.
- Execução individual e em lote.
- Processamento da cadeia vazia.
- Configurações instantâneas.
- Modo normal e modo de rastreio.
- Limite configurável de transições.
- Grafo interativo de estados.
- Visualização da fita computacional.
- Reprodução passo a passo.
- Controle de velocidade.
- Histórico navegável.
- Explicações didáticas das transições.
- API REST documentada.
- Suporte a Docker.

## Tecnologias

### Backend

- Python 3.12
- FastAPI
- Uvicorn
- Pydantic
- DefusedXML

### Frontend

- HTML5
- CSS3
- JavaScript ES Modules
- SVG
- Fetch API

### Testes e infraestrutura

- Pytest
- HTTPX
- Docker
- Docker Compose
- Git

## Modelo computacional

Uma Máquina de Turing é representada por:

M = (Q, Σ, Γ, δ, q₀, B, F)

Onde:

- Q: conjunto de estados.
- Σ: alfabeto de entrada.
- Γ: alfabeto da fita.
- δ: função de transição.
- q₀: estado inicial.
- B: símbolo branco.
- F: conjunto de estados finais.

A função de transição possui o formato:

δ(q, a) = (p, b, d)

O simulador utiliza:

- E: movimento para a esquerda.
- D: movimento para a direita.
- _: símbolo branco.

A computação é realizada através das operações:

1. Ler o símbolo na posição atual da cabeça.
2. Consultar a função de transição.
3. Escrever o novo símbolo.
4. Movimentar a cabeça.
5. Atualizar o estado.
6. Verificar as condições de parada.

## Resultados da computação

| Status | Descrição |
|---|---|
| accepted | Estado final alcançado |
| rejected | Ausência de transição em estado não final |
| invalid_input | Símbolos fora do alfabeto de entrada |
| step_limit_reached | Limite atingido sem conclusão |
| running | Computação em andamento |

O limite de passos não representa rejeição.

Uma Máquina de Turing pode executar indefinidamente,
e não existe um algoritmo geral capaz de decidir
a parada de todas as máquinas possíveis.

## Estrutura do projeto

    turing-machine/
    ├── backend/
    │   ├── app/
    │   │   ├── core/
    │   │   ├── parsers/
    │   │   ├── presentation/
    │   │   ├── schemas/
    │   │   ├── services/
    │   │   ├── api/
    │   │   ├── cli.py
    │   │   └── main.py
    │   └── requirements.txt
    ├── frontend/
    │   ├── index.html
    │   ├── css/
    │   └── js/
    ├── examples/
    ├── scripts/
    ├── tests/
    ├── Dockerfile
    ├── docker-compose.yml
    ├── render.yaml
    └── README.md

## Organização do código

| Módulo | Responsabilidade |
|---|---|
| core | Modelo formal e motor computacional |
| parsers | Importação JSON e JFLAP |
| presentation | Apresentação no terminal |
| schemas | Contratos HTTP |
| services | Orquestração das simulações |
| api | Endpoints REST |
| frontend | Visualização e interação |
| tests | Testes automatizados |
| examples | Máquinas de exemplo |
| scripts | Conversores e utilitários |

## Execução local

### Pré-requisitos

- Python 3.12 ou versão compatível.
- Git, caso seja utilizado o repositório.

### Criando o ambiente virtual

Windows PowerShell:

    python -m venv .venv
    .\.venv\Scripts\Activate.ps1

Linux ou macOS:

    python3 -m venv .venv
    source .venv/bin/activate

### Instalando as dependências

    python -m pip install -r backend/requirements.txt

### Iniciando o servidor

    python -m uvicorn backend.app.main:app --port 8001

Acesse:

    http://localhost:8001

### Documentação interativa da API

    http://localhost:8001/docs

## Execução com Docker

Construa e inicie o contêiner:

    docker compose up -d --build

Acesse:

    http://localhost:8001

Para encerrar:

    docker compose down

## Execução pelo servidor de hospedagem (simples):

    https://turinglab.onrender.com/

    OBS.: Espere uns 30 segundos para que o servidor carregue a aplicação

## Interface de linha de comando

### Ajuda

    python -m backend.app.cli --help

### Validar uma máquina

    python -m backend.app.cli validate examples/anbn.json

### Executar as cadeias de teste

    python -m backend.app.cli run examples/anbn.json

### Executar uma cadeia específica

    python -m backend.app.cli run examples/anbn.json --word aabb

### Modo de rastreio

    python -m backend.app.cli run examples/anbn.json --word aabb --mode trace

### Modo resumido

    python -m backend.app.cli run examples/anbn.json --mode none

### Cadeia vazia

    python -m backend.app.cli run examples/anbn.json --word=

### Limite de passos

    python -m backend.app.cli run examples/anbn.json --max-steps 1000

### Executar JFLAP

    python -m backend.app.cli run examples/simple.jff --alphabet a --word aaa

### Converter JFLAP para JSON

    python -m backend.app.cli convert examples/simple.jff examples/converted.json --alphabet a --word aaa

## Formato JSON

Exemplo de definição:

```json
{
  "estados": ["q0", "q1"],
  "alfabeto_entrada": ["a"],
  "alfabeto_fita": ["a", "_"],
  "estado_inicial": "q0",
  "estados_finais": ["q1"],
  "transicoes": [
    ["q0", "a", "q0", "a", "D"],
    ["q0", "_", "q1", "_", "D"]
  ],
  "cadeias_teste": ["a", "aa", "aaa", ""]
}
```

Cada transição possui cinco elementos:

    [origem, leitura, destino, escrita, direção]

A máquina acima reconhece a linguagem a*,
incluindo a cadeia vazia.

## Configurações instantâneas

A configuração instantânea representa o estado
atual, o conteúdo da fita e a posição da cabeça.

O estado é apresentado imediatamente antes
do símbolo lido.

Exemplo:

    CI 000: [q0]aabb
    CI 001: X[q1]abb
    CI 002: Xa[q1]bb

No modo de rastreio, também são apresentadas
as transições responsáveis por cada configuração.

A CLI exibe as configurações em fluxo,
sem armazenar todo o histórico na memória.

## API REST

| Método | Endpoint |
|---|---|
| GET | /health |
| GET | /api |
| GET | /api/examples |
| GET | /api/examples/{name} |
| POST | /api/validate |
| POST | /api/import/json |
| POST | /api/import/jflap |
| POST | /api/simulate |
| POST | /api/simulate/batch |

A interface web utiliza o backend Python como
fonte de verdade da computação.

## Testes automatizados

Para executar a suíte completa:

    python -m pytest tests/ -v

A suíte cobre:

- Manipulação e expansão da fita.
- Funções de transição.
- Validação formal.
- Aceitação e rejeição.
- Limites de execução.
- Configurações instantâneas.
- Controle de memória do histórico.
- Importação JSON e JFLAP.
- Interface de terminal.
- Integração HTTP.
- Disponibilização do frontend.

Também são utilizados testes exaustivos
dentro de conjuntos finitos de cadeias.

## Máquinas de exemplo

O diretório examples contém máquinas para
demonstrar diferentes comportamentos.

Entre elas:

- Reconhecimento de a^n b^n.
- Paridade binária.
- Reconhecimento de palíndromos.
- Substituição de símbolos.
- Incremento binário.
- Reconhecimento de a^n b^n c^n.
- Computação infinita.
- Máquinas com múltiplos estados.

## Limitações

- Suporte a máquinas determinísticas de uma fita.
- Movimentos permitidos: esquerda e direita.
- Movimentos estacionários do JFLAP não são suportados.
- O alfabeto de entrada deve ser informado na
  importação de arquivos JFLAP.
- Computações podem ser interrompidas por limite de passos.
- A API possui limites de tamanho e execução.
- O histórico web pode ser truncado para preservar memória.
- Grafos muito densos podem exigir ajustes manuais.

## Autor

Gleideson Freitas de Paiva Vieira