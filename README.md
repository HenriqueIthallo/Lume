# Lume 4.2.0 · Referências e atualizações

No estúdio, use + para importar e anexar até três referências PNG, JPEG ou WebP de até 2 MiB cada. Envie junto com o pedido de modelagem. As imagens acompanham os passes dessa tarefa. Para outro pedido, anexe de novo.

Configure **Ultra profundo** e autorize o envio das três vistas em Provedor e modelo se o modelo aceitar imagens. O estúdio agora gera PNGs da própria cena mesmo sem o Blender instalado. Veja os ângulos nos anexos da conversa. A prévia local usa cores e sombras simples, sem texturas. Uma captura não garante que a API tenha interpretado a imagem.

Quando uma rota marcada como gratuita encerra o fluxo sem enviar texto ou ferramentas, o app tenta uma vez sem streaming, respeitando a fila e o orçamento. A interface distingue filtragem, ausência de resposta e limite informado pelo provedor.

No APK, use Menu → Verificar atualizações. O app consulta a versão pública no GitHub ao abrir, no máximo uma vez ao dia após consulta bem-sucedida. Escolha Baixar para abrir o navegador e confirme a instalação no Android. Aguarde as tarefas terminarem.

Na CLI 4.2.0 com origem cadastrada, use `lume update` para verificar a assinatura Ed25519 e instalar uma versão nova. A chave pública fica no núcleo. A assinatura fica em cli-signature.b64 e cobre versão e SHA-256 do ZIP. O autoteste precisa passar antes da troca. Use `lume update check` para apenas consultar ou `lume update rollback` para restaurar a cópia local. A versão antiga ainda precisa do hash uma última vez. Canais personalizados com chave própria mantêm prioridade.


Em Blender Live, peça ao agente para esculpir como massinha. Exemplo de pedido

> Faça uma cabeça de raposa em argila. Comece com uma esfera de 32 segmentos. Use esculpir para puxar focinho e orelhas com simetria X, escavar as órbitas, marcar vincos e alisar as bochechas. Salve em etapas.

A ferramenta esculpir atua sobre uma peça por vez no aplicativo e no Termux. Cada lote validado atualiza o estúdio e o histórico. A peça vira uma malha em coordenadas globais. Use puxar, inflar com força positiva ou negativa, alisar, achatar, pinçar e vinco. Até 24 pinceladas por lote, com espelho opcional no plano global X, Y ou Z. A subdivisão linear cria vértices adicionais antes da deformação. Limites por peça de 24 mil vértices e 26 mil faces. Use lotes pequenos. Não há remalhamento automático ou pincel tátil.

Em Provedor e modelo, ajuste chamadas por minuto conforme seu contrato. O máximo configurável é 30 para api.sandbase.ai, inclusive por alias, e 6.000 para outros servidores. Respostas HTTP 429 continuam pausando a fila. O teto configurado não altera a cota real.


## Primeiros passos
No Android ARM64 (8 ou mais recente), instale Lume.apk da seção Releases. Abra o app, permita notificações, toque no modelo e cadastre o provedor. O APK já contém o núcleo e a interface. O chat com modelo remoto requer Internet. O serviço inicia ao abrir o app. Use Início para trabalhar em segundo plano e a notificação para voltar ou encerrar. O Android pode suspender o serviço. No Android 15, o tipo dataSync tem orçamento de seis horas em segundo plano por período de 24 h, renovado ao retornar ao primeiro plano. Não há reinício no boot.

Os espaços do APK e do Termux são independentes. Para migrar arquivos, exporte o projeto em ZIP e importe no outro ambiente. Não inclui histórico ou credenciais. Guarde uma cópia antes de desinstalar. O seletor do APK salva até 35 MB por exportação. O estúdio WebGL, a edição, as tarefas e o chat compartilham o núcleo. Blender nativo, X11, executáveis externos e comandos do sistema continuam no Termux. No APK, atualize instalando a próxima versão assinada sobre a atual.

## Brasa
Abra Brasa no cabeçalho e escolha alertas locais ou revisão com IA. Só o projeto ativo é monitorado, com verificações espaçadas, enquanto o servidor está aberto. Datas, tamanhos e nomes identificam mudanças. O botão Conferir agora compara o estado atual ao anterior. O CLI oferece `lume brasa` e `lume brasa scan` com o serviço fechado. Uma revisão de IA inclui até quatro etapas e pode enviar conteúdo ao provedor configurado. Após seis revisões é preciso reativar. Desativar a rotina não cancela revisões já na fila. Use Tarefas para interrompê-las. Em Menu → Biblioteca de habilidades escolha, adapte e salve um dos dez guias. Consulte projetos públicos pelo painel Roblox ou peça ao agente para listar pastas e ler referências. Não são instalados programas desses repositórios.


## Blender Live

Abra **Blender Live** no navegador e peça um modelo. Com streaming de ferramentas, a prévia exibe peças completas, trechos de curvas e pontos de malha assim que há coordenadas válidas. As prévias são temporárias. Só a operação validada grava a cena. O navegador recebe as peças alteradas e redesenha a cena. Se o provedor agrupar os argumentos, a atualização pode aparecer de uma só vez. Abra **Histórico** para girar, comparar e restaurar até 12 gravações recentes do editor por projeto. A restauração exige tarefas encerradas.

Para usar a aplicação gráfica, selecione o projeto antes de iniciar `DISPLAY=:1 lume studio` com o Termux:X11 ativo. O painel lateral N → Lume controla a sincronização. Durante a geração o Blender desenha um contorno laranja provisório. Ao salvar, substitui apenas as malhas alteradas da coleção ao vivo. Salve seu arquivo .blend antes de encerrar.

Para editar nos dois sentidos, marque **Enviar malhas editadas ao Lume** antes de começar. Volte ao modo Objeto após modificar a malha. O Lume pode receber vértices, faces, transformações, cor básica, metal, rugosidade e emissão do primeiro material, novas malhas e exclusões. A geometria volta em coordenadas globais. Use nomes curtos e únicos e deixe ao menos uma peça. Não há sincronização completa de modificadores, rigs, animação, UV, nós ou texturas. Separe a coleção antes de edições que deseja manter só no Blender. Em conflito, separe para preservar sua versão ou recarregue a cena do Lume.

No perfil, **Ultra · enviar 3 vistas da cena ao modelo com visão** vem desligado. Ative somente se o provedor aceitar imagens. Quando houver outro passe após as etapas 1, 3 e 5, o Lume pode renderizar três ângulos com Blender ou com o renderizador local e enviá-los com o próximo pedido. Pode consumir tempo, dados e tokens. Se a captura falhar, a revisão continua por geometria. Se a API recusar as imagens, desligue a opção e retome.

## Ultra profundo

Abra o perfil do modelo e escolha **Detalhe da modelagem → Ultra profundo**. Revise o limite de chamadas e salve. O botão **Usar 36 etapas** ajusta o limite para todo o perfil. O estúdio respeita o menor limite entre esse valor e 72 etapas, inclusive se o perfil estiver configurado para execução contínua. O orçamento de tokens é conferido entre chamadas. O esforço de raciocínio do provedor é independente.

Abra o painel Blender na sessão do modelo e peça o refinamento. No terminal, use `lume qualidade ultra` e depois `lume modelar "Refine mantendo a silhueta e as cores"`. Volte com `lume qualidade detalhado`.

O estúdio trabalha em até seis passes. Revisa estrutura, encaixes, formas secundárias, detalhes finos, materiais e acabamento. Após cada passe, compara versões, mede a geometria e indica possíveis peças isoladas ou coincidentes. Por padrão, a análise é geométrica. O agente pode parar antes se não iniciar edições, após duas revisões seguidas sem versão inédita ou ao atingir os limites. Pode levar tempo e consumir muitas chamadas. Pause ou interrompa pelo painel.

Em **Blender → Objetos → Versões do Ultra**, restaure uma das oito versões mais recentes do projeto, incluindo a cena de partida quando disponível. A restauração exige tarefas encerradas no projeto e pode ser desfeita. O limite global por cena é de 256 peças, 64 mil faces, 105 mil vértices, 130 mil triângulos e 4 MB de JSON. Os limites por malha individual continuam valendo.

![Bola de fogo renderizada no Blender](Fogo.png)

## Modelagem e esforço na 3.2.0

Abra o seletor de modelo e escolha **Detectar limites e esforço**. A consulta usa /models na rota selecionada, procura o ID exato e mostra o contexto e a saída em tokens quando declarados. O histórico local continua em caracteres. Se a saída configurada ultrapassar o máximo detectado, revise a redução no formulário e salve. O Lume não aumenta o limite sozinho.

**Padrão do provedor** omite reasoning_effort. Se a API não listar níveis, use a seleção manual com cuidado. Testar esforço envia uma mensagem curta de até 32 tokens de saída, sem histórico ou ferramentas, após confirmação. Pode gerar cobrança. Sucesso indica que o pedido passou pela API, que ainda pode ignorar o campo. No terminal use `lume capacidades`, `lume esforco high` ou `lume esforco auto`.

Detalhe da modelagem controla as instruções e o teto de etapas por pedido no estúdio. Rascunho usa até 6, Detalhado até 20 e Refinado até 40. O limite de chamadas escolhido e o orçamento continuam valendo. O modelo pode terminar antes.

Em uma sessão nova, abra **Blender → Objetos → Exemplo · Bola de fogo**. O exemplo local editável tem 57 peças e 12.032 faces. As curvas usam pontos [x,y,z,raio]. A prévia local usa WebGL quando disponível. Materiais aceitam metal, rough e glow. A imagem no navegador pode diferir do render do Blender.

Com `lume install blender`, o agente do estúdio pode aplicar chanfro, subdivisão, suavização, torção, curvatura, afunilamento, espessura e redução de polígonos em lotes. A ferramenta modificar_blender executa o Blender em segundo plano e devolve a geometria calculada. Os modificadores ficam incorporados à malha. Em tarefas do estúdio que alteram a cena, o Lume tenta anexar o .blend final automaticamente. Desative essa opção no perfil para economizar tempo e armazenamento. O motor pode exigir muita RAM. O agente usa operações validadas, sem scripts Python livres.

## Retomada na 3.1.1

Se a rede cair, envie “Continua” na mesma conversa. Pedidos interrompidos permanecem no contexto recente. Tarefas do Blender retomadas em Tarefas mantêm as ferramentas de modelagem. Uma cena nova só cria Estudio.json ao salvar a primeira peça. Em modelos com sufixo -free ou :free, o Lume tenta uma reconexão por etapa após falhas transitórias sem texto de resposta. A nova chamada conta na cota.

Agentes paralelos, chat com streaming, criação de jogos Roblox e modelos 3D no navegador do celular.

[Instalador](./Lume-3.sh?raw=true) · [ZIP do aplicativo](./Lume-3.zip?raw=true) · [Guia e comandos](LEIA-ME.md)

## Projetos e terminal na 3.1.0

Use **Nova conversa** para criar uma pasta exclusiva em `~/Lume/.projetos/`. As conversas anteriores continuam nos projetos originais. A equipe de uma tarefa compartilha o projeto dela. O painel usa um projeto ativo por vez, inclusive nas outras abas. Tarefas em execução mantêm a própria pasta. A rolagem automática começa desligada. Ative no menu ou toque em ↓ para ir ao fim uma vez.

O modo Autônomo vem selecionado em novas sessões. Ele pode criar, editar e apagar arquivos locais sem perguntar a cada passo. Para revisar cada escrita de texto, selecione Agente. O modo Leitura evita edições de arquivos. Os dados usados na conversa e os resultados das ferramentas seguem para os provedores configurados. Consultas web e operações externas sensíveis continuam com confirmação. Não guarde segredos na pasta do projeto. Os filtros não reconhecem todo conteúdo confidencial.

Feche o servidor com Ctrl+C antes dos comandos de projeto. Use `lume agents` para acompanhar tarefas em outro terminal.

    lume nova Jardim
    lume sessoes
    lume abrir "Nome completo mostrado em sessoes"
    lume historico
    lume exec "Crie uma página de apresentação em HTML"
    lume modelar "Crie uma árvore com tronco e copa em etapas"
    lume chat
    lume ajuda

Use `lume` seguido de pwd, ls, tree, grep TERMO, cat, head, tail, stat, sha256, wc, touch, mkdir, cp, mv ou rm. Use caminhos relativos. Para gravar um novo arquivo, execute `lume put notas.txt < entrada.txt`. Para reverter a última alteração, use `lume undo notas.txt`. No chat do terminal, use `/novo` e `/cli ls`. A ferramenta terminal do modelo usa uma lista fixa de comandos internos, sem shell livre. O isolamento é aplicado pelo Lume e não limita outros programas do Termux.

## Modelagem ao vivo

Em **Blender**, peça um modelo e acompanhe cada gravação em Estudio.json. Use Objetos para duplicar, remover ou transformar peças. WebGL acelera a prévia quando disponível. GLB, OBJ e o pacote ZIP funcionam sem instalar Blender.

Para a interface completa, instale o [aplicativo Android Termux:X11](https://github.com/termux/termux-x11/releases/tag/nightly). No Termux, com o projeto selecionado, execute uma vez os dois primeiros comandos. Inicie o servidor X se ainda estiver parado e abra o aplicativo.

    pkg install x11-repo && pkg install termux-x11-nightly
    lume install blender
    termux-x11 :1 &
    DISPLAY=:1 lume studio

No Blender abra a barra lateral com N e escolha Lume. Envie pedidos pelo painel ou pelo navegador. A sincronização vai do projeto aberto na inicialização para uma coleção do Blender e pausa ao trocar de projeto. Para vincular outra sessão, salve e reinicie o estúdio nela. Marque a opção de retorno para compartilhar as edições de malha com a sessão. Salve o .blend antes de encerrar. O modo gráfico pode exigir muita memória e usa renderização por software no Debian.

## Imagens de cor sólida na 3.0.4

Em modo Agente, peça “Use imagem_cor para gerar azul.png em #2E86DE com 512 × 512 e anexe aqui”. A ferramenta grava um PNG novo e o anexa no mesmo passo. Funciona sem Blender. O painel também mostra miniaturas de SVGs simples com formas geométricas.

Para criar a mesma imagem no projeto ativo sem chamadas ao provedor, feche o painel e execute `lume cor '#2E86DE' azul.png 512 512`. Use aspas ao redor da cor. As dimensões aceitam de 1 a 4096 pixels por lado. O comando preserva arquivos existentes. Para renderizar cenas 3D, instale o motor opcional com `lume install blender`.

## Correção para Termux na 3.0.3

O comando `lume teste` verifica o bloqueio de arquivos com múltiplos links mesmo em instalações do Python sem `os.link`. Quando a criação de links físicos está indisponível, o teste usa um arquivo temporário com a contagem de links simulada. O terminal informa qual método foi usado. A política da pasta de trabalho continua exigindo um único link.

Em caso de falha inesperada, o autoteste mostra o tipo de exceção, o arquivo interno e a linha do erro. O diagnóstico omite o conteúdo das mensagens e os caminhos do aparelho.

## Conexão em redes móveis e recuperação

A versão 3.0.2 suporta o prefixo padrão de NAT64 para destinos públicos. Use `lume rede` para diagnosticar o DNS. Se o Python tiver problemas no módulo pyexpat, o instalador oferece um reparo. Enquanto o XML estiver indisponível, o chat e a geração local de jogos continuam funcionando. Confira os mapas no Studio antes de publicar. Ao registrar uma origem explícita, o Lume arquiva o canal literal de exemplo DONO/REPO sem remover chaves.

## Novidades

O menu mostra a versão exata e pesquisa o conteúdo de mensagens recentes do projeto. O painel mantém os rascunhos ao trocar de conversa na mesma aba. O comando `lume update status` mostra o canal de atualização e a cópia disponível para reversão.

Quem usa da versão 3.0.0 até a 4.1.0 com a origem configurada pode fechar o painel com Ctrl+C e usar `lume update`. Informe o SHA-256 do ZIP fornecido pelo mantenedor. Para configurar a origem pública pela primeira vez, use `lume update source DONO/Lume` com o nome da conta no lugar de DONO.

## Instalação pelo celular

Feche o Lume antigo com Ctrl+C. Baixe o instalador usando o link acima e confira o SHA-256 com o valor do mantenedor. Substitua DONO pelo nome da conta do repositório. Se o Termux precisar acessar a pasta Download pela primeira vez, use `termux-setup-storage`.

```bash
bash /sdcard/Download/Lume-3.sh DONO/Lume
lume
```

O instalador verifica as dependências e oferece a preparação opcional do Blender via Debian e a instalação do FFmpeg. Sem esses extras você pode abrir o painel, usar o gerador de jogos, criar malhas e exportar GLB ou OBJ.

## Experimente

- **Tarefas** permite alternar entre conversas e acompanhar os agentes que trabalham em segundo plano.
- **Equipe** configura o número de consultas simultâneas, perfis por especialidade e notificações. Selecione o modo Equipe no chat para habilitar delegação.
- **3D → Gerar árvore** gera uma árvore local. Exporte o modelo ou renderize um giro MP4 com Blender e FFmpeg.
- **Roblox → Criar jogo local** gera Pomar das Ilhas como RBXLX e ZIP para Rojo. Abra no Studio e escolha Play para gerar o cenário. Teste em um lugar privado antes de publicar.

O chat envia ao provedor mensagens, anexos selecionados e resultados das ferramentas. Guarde credenciais fora da pasta do projeto. O controle de acesso é aplicado pela aplicação. Outros processos com os mesmos direitos no Termux podem ler dados locais.

## Atualizar

Use `lume update check` e `lume update` com o Lume fechado. O canal por hash registrado pelo instalador pede o SHA-256 do ZIP quando encontra uma versão superior. O canal opcional de releases assinadas requer chave pública e manifesto. Veja [as diferenças no guia](LEIA-ME.md#atualizar). Use `lume update rollback` para voltar à versão anterior compatível.

## Testar e compilar

```bash
python -I build.py
python -I Lume-3.zip teste
```

O autoteste usa dados temporários e provedores simulados. Ele não publica no Roblox, não envia chaves e não exige uma conta de IA. A atualização mantém os pacotes legados da série 2 para compatibilidade.
