# PaperSmart · Etapa 1

Aplicativo local em Python, Flask, Jinja2, HTML e CSS. SQLite já vem com Python. Use uma pasta com permissão de escrita. A primeira instalação precisa de internet. Depois o sistema roda offline.

## Primeiro acesso no Windows

1. Instale Python 3.12 com o inicializador py ou com Python no PATH. Extraia o ZIP inteiro antes de executar.
2. Na pasta PaperSmart abra Iniciar.bat. Ele cria o ambiente virtual .venv, instala as dependências se faltarem e inicia o servidor. Mantenha o terminal aberto.
3. Acesse http://127.0.0.1:5000 no navegador. Para encerrar use Ctrl+C no terminal. Use o mesmo arquivo para reabrir.

### Alternativa manual no terminal do VS Code

Abra a pasta que contém app.py e selecione Terminal → Novo Terminal. No Windows:

    py -3 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe app.py

No Linux ou macOS:

    python3 -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
    .venv/bin/python app.py

O primeiro comando isola as bibliotecas. O segundo instala Flask e pytest. O terceiro inicia o programa. No VS Code, use Python: Select Interpreter e selecione .venv.

## Roteiro de demonstração

1. Clique em Carregar exemplo e depois Analisar lista. Cada linha exige uma quantidade de 1 a 999, seguida de espaço e descrição. Também aceita “2x lápis HB”. Máximo de 100 itens e 12.000 caracteres.
2. Há duas pendências. Selecione o caderno Sol e deixe a pasta azul fora. Clique em Recalcular. O total parcial esperado é R$ 46,50. Troque para Lua e recalcule para ver R$ 53,50.
3. Salvar orçamento recalcula com os valores atuais do banco. Confira o resultado. Use Ctrl+P e selecione Salvar como PDF. Desative os cabeçalhos do navegador se desejar. Para voltar a uma lista salva, use Histórico → Abrir → Reutilizar lista. As escolhas são refeitas com o catálogo atual.
4. Em Catálogo, cadastre Pasta azul, preço 5,25 e estoque 10. Reutilize o exemplo com o caderno Sol. O total agora é R$ 51,75. O orçamento anterior continua parcial.
5. Em Editar é possível alterar os dados ou confirmar a exclusão. Produtos iniciais têm valores fictícios e 30 unidades cada. Confira todos os campos antes de salvar, pois editar remove o rótulo de exemplo.

## Como estudar o código

- app.py cria a aplicação, define as rotas e valida formulários com um token de sessão. A página inicial envia school_list por POST para /analyze. O campo action escolhe análise, edição, recálculo ou gravação.
- services/list_parser.py usa a compreensão de lista com strip e splitlines para ignorar espaços e linhas vazias. A expressão regular divide quantidade e descrição. Para “2 cadernos 96 fls”, parse_list devolve uma lista com Line(2, "cadernos 96 fls").
- services/product_matcher.py converte a descrição no conjunto de termos caderno, 96 e folha. O operador <= entre conjuntos exige que todos apareçam no produto. Os dois cadernos de 96 passam. O de 80 fica fora. O custo cresce com o número de linhas multiplicado pelo tamanho do catálogo.
- services/budget_service.py monta as opções e valida cada escolha. Counter soma quantidades repetidas por produto. O servidor lê preços em centavos e multiplica 2 por 1200 para obter 2400. money converte o valor em R$ 24,00 só na apresentação.
- database.py cria as tabelas products e quotes. Cada orçamento guarda o texto original e uma cópia em JSON dos itens selecionados. Os preços anteriores sobrevivem às edições. O banco usa parâmetros SQL para os dados informados.
- templates/base.html contém o menu e o formulário de proteção. index recebe a lista, results apresenta a revisão, products e edit gerenciam o catálogo, history e budget exibem os orçamentos. static/style.css inclui regras para celular e impressão.
- tests/test_papersmart.py exercita as funções e as rotas Flask com um banco temporário. Execute na pasta do projeto com .venv\\Scripts\\python.exe -m pytest -q no Windows ou .venv/bin/python -m pytest -q no Linux e macOS.

Para acompanhar a execução no VS Code, coloque um breakpoint em rows = review dentro de app.py. Inicie app.py com F5 usando o depurador Python e envie o exemplo. Observe source, use F11 para entrar na função e F10 para avançar. Examine options e choice. Tente acrescentar um plural em ALIASES e um teste que falhe antes da alteração e passe depois.

## Manutenção e limites

- Com o servidor parado, copie instance/papersmart.db para uma pasta de backup. Para restaurar, pare o servidor e recoloque uma cópia nesse caminho. Não apague o arquivo sem backup. Um banco novo vem com a demonstração.
- O programa é individual e local, sem login ou publicação. Evite dados pessoais nas listas. Orçar não baixa nem reserva estoque. Rascunhos se perdem ao sair da revisão. Mudanças no catálogo entre revisão e gravação podem alterar o preço, portanto confira o orçamento final.
- A busca ignora ordem, alguns plurais e acentos. Não interpreta contexto ou equivalências de embalagens. Confira descrições genéricas, decimais e unidades. Para buscar outro produto use Editar lista. Leitura de foto, PDF de entrada, integração com a loja, IA e importação de planilhas ficam para etapas posteriores.
- Se aparecer ModuleNotFoundError, reinstale os requisitos com o Python da .venv. Se a porta estiver ocupada, encerre a outra instância ou altere port=5000 no fim de app.py e abra a nova porta. Formulário expirado após reiniciar o servidor exige reabrir a página. Se o banco estiver bloqueado, feche outros processos que estejam gravando nele.
