# Lume Lab 5.0.0 · prévia para Android ARM64 e Termux

Instale Lume-Lab.apk ao lado do Lume 4.2. O identificador app.lume.lab e o certificado são novos. Dados, projetos, históricos e perfis ficam separados. Para importar os arquivos, exporte um ZIP no Lume antigo. Não desinstale a versão antiga antes de conferir seus backups.

## Motor OpenCode

Abra OpenCode na barra de tarefas e toque em Consultar catálogo. Escolha um ID completo e, se necessário, informe sua chave Zen para opencode/. O catálogo pode mostrar modelos que requerem chave, assinatura ou créditos. Não há promessa de acesso gratuito. Escolha Usar OpenCode e envie uma mensagem de texto. Para voltar às ferramentas do Lume, use Usar Lume. O modo Restrito envia só a mensagem atual ao provedor normal.

No APK, o motor vem incluído e só é iniciado ao consultar o catálogo ou enviar um pedido nesse modo. Não exige Termux, PRoot nem outro servidor. A inferência ocorre no provedor. Cada pedido executa opencode run em diretório temporário com configuração de ferramentas negadas. Não abre o servidor web do OpenCode. A interface mostra eventos e partes de texto assim que a CLI os emite. Até seis turnos do mesmo chat, motor e modelo são reutilizados. Não há montagem da pasta de trabalho ou integração de plugins. A restrição é por configuração do motor, não por usuário separado do Android. Instruções maliciosas continuam possíveis. Não envie credenciais no chat.

O motor deriva de https://github.com/hi77x/opencode-android e do OpenCode em https://github.com/anomalyco/opencode. Consulte OPENCODE-LICENSE.txt. Este é um cliente independente. A compilação inclui o motor e dispensa a interface web original. O aplicativo não é afiliado à equipe do OpenCode.

## Instalação separada no Termux

Com Python e OpenSSL instalados, rode python -I Lume-Lab.zip instalar seguido do nome do repositório GitHub (conta/Lume). Inicie com lume-lab. As atualizações usam lume-lab update e a origem lume-lab. A CLI preserva os comandos do Lume, com pasta ~/LumeLab e dados em ~/.lume-lab. Se quiser usar OpenCode na CLI, ela requer uma instalação compatível do executável em $PREFIX/bin/opencode. A instalação do APK é independente.

- lume-lab opencode modelos
- lume-lab opencode modelo opencode/ID
- lume-lab opencode chave
- lume-lab opencode "Explique uma função recursiva"

A documentação das edições anteriores abaixo usa o nome lume. Substitua por lume-lab. Não use os instaladores da série 3 para instalar o Lab.

---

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

## Modelagem e esforço na 3.2.0

Abra o seletor de modelo e escolha **Detectar limites e esforço**. A consulta usa /models na rota selecionada, procura o ID exato e mostra o contexto e a saída em tokens quando declarados. O histórico local continua em caracteres. Se a saída configurada ultrapassar o máximo detectado, revise a redução no formulário e salve. O Lume não aumenta o limite sozinho.

**Padrão do provedor** omite reasoning_effort. Se a API não listar níveis, use a seleção manual com cuidado. Testar esforço envia uma mensagem curta de até 32 tokens de saída, sem histórico ou ferramentas, após confirmação. Pode gerar cobrança. Sucesso indica que o pedido passou pela API, que ainda pode ignorar o campo. No terminal use `lume capacidades`, `lume esforco high` ou `lume esforco auto`.

Detalhe da modelagem controla as instruções e o teto de etapas por pedido no estúdio. Rascunho usa até 6, Detalhado até 20 e Refinado até 40. O limite de chamadas escolhido e o orçamento continuam valendo. O modelo pode terminar antes.

Em uma sessão nova, abra **Blender → Objetos → Exemplo · Bola de fogo**. O exemplo local editável tem 57 peças e 12.032 faces. As curvas usam pontos [x,y,z,raio]. A prévia local usa WebGL quando disponível. Materiais aceitam metal, rough e glow. A imagem no navegador pode diferir do render do Blender.

Com `lume install blender`, o agente do estúdio pode aplicar chanfro, subdivisão, suavização, torção, curvatura, afunilamento, espessura e redução de polígonos em lotes. A ferramenta modificar_blender executa o Blender em segundo plano e devolve a geometria calculada. Os modificadores ficam incorporados à malha. Em tarefas do estúdio que alteram a cena, o Lume tenta anexar o .blend final automaticamente. Desative essa opção no perfil para economizar tempo e armazenamento. O motor pode exigir muita RAM. O agente usa operações validadas, sem scripts Python livres.

## Retomada na 3.1.1

Se a rede cair, envie “Continua” na mesma conversa. Pedidos interrompidos permanecem no contexto recente. Tarefas do Blender retomadas em Tarefas mantêm as ferramentas de modelagem. Uma cena nova só cria Estudio.json ao salvar a primeira peça. Em modelos com sufixo -free ou :free, o Lume tenta uma reconexão por etapa após falhas transitórias sem texto de resposta. A nova chamada conta na cota.

Servidor de chat no aparelho com agentes, arquivos e ferramentas de criação. A inferência usa o provedor escolhido.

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

## Instalar ou atualizar a versão 2

Encerre o Lume antigo com Ctrl+C. Baixe o instalador Lume-3.sh do repositório, confira o SHA-256 em uma mensagem confiável do mantenedor e execute no Termux. Substitua DONO pelo proprietário correto. Se o Android impedir o acesso a Download, use `termux-setup-storage` uma vez e revogue a permissão depois, ou copie o arquivo para a pasta pessoal do Termux.

    bash /sdcard/Download/Lume-3.sh DONO/Lume
    lume

O instalador verifica as dependências, confere o ZIP interno, executa testes e oferece Blender e FFmpeg na sessão interativa. Pressione Enter para pular os extras. O código fica fora da pasta de projetos. Se já tem as dependências e prefere o ZIP, use `python -I /sdcard/Download/Lume-3.zip instalar DONO/Lume`. O instalador registra a origem pública no aparelho. Sem o argumento DONO/Lume, configure-a depois com `lume update source DONO/Lume`.

O ZIP é o próprio programa, com todo o código-fonte. Não o extraia na pasta de trabalho. A instalação mantém as configurações. A primeira execução migra o histórico e as edições do Lume 1 para o projeto Principal. Não reinstale o Lume 1 sobre a base migrada.

Execute `lume` sempre que quiser abrir o painel. Se o Android não abrir o navegador, use o endereço completo mostrado no Termux. O trecho depois de # dá acesso ao painel, mantenha-o privado. Ctrl+C encerra a sessão. Para ver o estado enquanto o painel roda, use lume agents em outra sessão.

## Imagens de cor sólida na 3.0.4

Em modo Agente, peça “Use imagem_cor para gerar azul.png em #2E86DE com 512 × 512 e anexe aqui”. A ferramenta grava um PNG novo e o anexa no mesmo passo. Funciona sem Blender. O painel também mostra miniaturas de SVGs simples com formas geométricas.

Para criar a mesma imagem no projeto ativo sem chamadas ao provedor, feche o painel e execute `lume cor '#2E86DE' azul.png 512 512`. Use aspas ao redor da cor. As dimensões aceitam de 1 a 4096 pixels por lado. O comando preserva arquivos existentes. Para renderizar cenas 3D, instale o motor opcional com `lume install blender`.

## Correção para Termux na 3.0.3

O comando `lume teste` verifica o bloqueio de arquivos com múltiplos links mesmo em instalações do Python sem `os.link`. Quando a criação de links físicos está indisponível, o teste usa um arquivo temporário com a contagem de links simulada. O terminal informa qual método foi usado. A política da pasta de trabalho continua exigindo um único link.

Em caso de falha inesperada, o autoteste mostra o tipo de exceção, o arquivo interno e a linha do erro. O diagnóstico omite o conteúdo das mensagens e os caminhos do aparelho.

## Conexão e XML na 3.0.2

- `lume rede` consulta apenas o DNS do provedor ativo e dos dois servidores GitHub. Mostra as famílias de endereços sem imprimir IPs ou credenciais. O prefixo NAT64 padrão é aceito somente quando o IPv4 interno passa pela política de endereços públicos. A conexão HTTPS mantém a validação do certificado do domínio original.
- A instalação com uma origem explícita arquiva o canal de exemplo literal `DONO/REPO` na pasta privada e preserva as chaves. Canais assinados reais mantêm prioridade. Para recuperar a configuração em uma instalação existente, use `lume update source` seguido do nome real da conta e do repositório separados por barra.
- O instalador testa a leitura XML e oferece atualizar python e libexpat se o teste falhar. Se o carregamento de pyexpat continuar falhando, o chat, os projetos e a exportação do Pomar funcionam. A inspeção, a validação e a edição de XML ficam indisponíveis. Confira o arquivo exportado no Studio. Use `lume repair` para tentar reparar e testar em outro processo. Se o gerenciador sugerir uma atualização ampla, confira as mudanças do Termux antes de prosseguir.

## Novidades da 3.0.1

- Abra o menu para conferir a versão e buscar títulos, perguntas, respostas e orientações do projeto ativo. Digite dois caracteres para pesquisar mensagens. A busca ignora acentos e maiúsculas, exibe um trecho por conversa e leva até a mensagem. Considera até 300 interações recentes do projeto, com limite de processamento e até 40 conversas encontradas pelo conteúdo.
- Alterne entre conversas na mesma aba para recuperar texto, imagens selecionadas, modo e opção Web. Até 30 rascunhos ficam em memória. Cada projeto tem um espaço para mensagem nova. Recarregar ou fechar a página apaga os rascunhos. O envio limpa o rascunho correspondente.
- Use `lume update status` para conferir a versão, a origem e a cópia disponível para reversão, inclusive com o painel aberto. Essa consulta é local.

## Tarefas, sessões e equipe

Inicie uma tarefa, toque no botão de nova conversa e envie outra. As sessões ativas aparecem na barra superior. Cada uma fica ligada ao projeto em que nasceu. Abra Tarefas para alternar, pausar, encerrar ou atender a um pedido de aprovação. A central também mostra tarefas recentes do projeto ativo. Uma sessão web pode coordenar até 16 tarefas. O painel aceita novas orientações e imagens durante o trabalho para a próxima chamada ao modelo. O botão Parar fica separado de Enviar.

- **Conversa** responde à mensagem sem ferramentas de arquivos. O acesso Web pode ser ligado à parte.
- **Leitura** permite pesquisa nos arquivos e inspeção de scripts.
- **Agente** pede autorização para gravar alterações.
- **Autônomo** cria um checkpoint e pode salvar textos e gerar recursos locais automaticamente. Para alterar texto existente, precisa reler a versão atual. Operações externas e ações com permissões próprias ainda pedem confirmação.
- **Equipe** acrescenta a ferramenta delegar. O coordenador pode reunir até quatro especialistas por grupo, com doze delegações no total. Há somente um nível de delegação. Planejamento e revisão fazem leitura. Os demais podem gravar como no modo Autônomo. Subagentes podem retornar anexos e resultados ao coordenador.

Abra Equipe para escolher de uma a seis consultas simultâneas. O padrão é três. Cada função pode usar um perfil já salvo. Use somente perfis de confiança, pois o conteúdo lido será enviado a eles. Cada agente tem seu próprio limite de etapas e orçamento de tokens. O perfil principal e os auxiliares compartilham a cota por servidor. Use Economia para limitar a concorrência a uma consulta. O app também a reduz quando a memória disponível informada pelo sistema cai abaixo de aproximadamente 550 MiB.

Exemplo de pedido em Equipe

> Use delegar. Peça ao agente de mapa para criar um jogo Pomar com criar_jogo e ao de modelagem para criar uma árvore GLB com arvore. Trabalhem em arquivos separados. Anexe cada resultado e valide o mapa. Não publique.

Em caso de falha ou encerramento pelo Android, use `lume resume`, abra Tarefas e revise o item interrompido. A retomada usa o perfil atual, orientações e registros parciais. Não reinicia automaticamente operações externas, nem reproduz uma requisição perdida. Confira os arquivos antes de continuar e reanexe imagens necessárias. Notificações dependem de Termux:API compatível, `lume install avisos`, permissão do Android e do seletor em Equipe. O sistema pode parar o processo. As notificações usam apenas o estado da tarefa.

## Anexos e ferramentas

Use **anexar** para mostrar um arquivo pronto durante a tarefa. O Lume guarda uma cópia local por conversa, até 24 anexos por tarefa e 256 MiB de cópias por projeto. Apagar uma conversa remove suas cópias. O painel exibe imagens, áudio, vídeo e texto. O visualizador 3D aceita GLB do Lume e OBJ simples. A prévia estática de HTML e SVG remove scripts, links e elementos dinâmicos. Para enviar uma imagem gerada ao provedor, use revisar_imagem e aprove apenas se o modelo aceitar visão. O arquivo pode conter informações privadas.

As ferramentas também geram ZIP, inspecionam arquivos, consultam os dois repositórios públicos cadastrados com autorização e convertem mídia via FFmpeg. No menu, salve instruções reutilizáveis em Biblioteca de habilidades. Cada projeto tem sua própria lista. Os guias são textos.

## Provedores

Escolha um dos 21 perfis ou configure um endpoint HTTPS compatível com Chat Completions. Para SandBase, obtenha a chave em https://www.sandbase.ai/console e digite-a no campo próprio. O ID inicial é `deepseek/deepseek-v4.1-flash:free`. Confira o catálogo, o preço e o suporte do modelo antes de usar outra rota. O Lume nunca troca de modelo automaticamente.

Em Conversa, use o chat. Em Leitura, experimente “Procure os scripts Luau e explique como se comunicam”. Em Agente, tente “Monte um plano, crie uma cena de cristal com base hexagonal e exporte GLB”. O modelo precisa aceitar ferramentas. Leituras compatíveis podem ocorrer em paralelo. O modo Agente pede aprovação para escritas e consultas externas. O botão Web permite consultar texto de endereços HTTPS públicos com confirmação. Uma página pode conter instruções maliciosas. Revise cada URL e edição.

Acompanhe o texto por streaming, os argumentos das ferramentas, as aprovações e o uso de tokens. A seção de raciocínio ao vivo aparece apenas quando a API envia esse campo. O Lume não salva esse campo no histórico. Em etapas com ferramentas, ele pode voltar ao mesmo provedor para continuar a tarefa. Cache e contagens exatas dependem da API. O símbolo ≈ indica estimativas.

A pausa entra em vigor entre etapas ou ações. A chamada atual pode terminar. Parar não reverte ações já feitas. Cinco ações idênticas seguidas encerram a tarefa. A execução contínua usa 0 em Chamadas por vez. Valores altos podem gerar cobranças. O orçamento em tokens é conferido entre chamadas e uma chamada pode ultrapassá-lo. Com 0, o orçamento fica desativado. O limite de saída solicitado depende do teto real do modelo. O histórico inclui até 20 turnos anteriores dentro do limite de caracteres configurado.

Todas as chamadas locais para api.sandbase.ai compartilham a janela de 30 por 60 segundos, com intervalo mínimo de 2,05 s. O contador persiste entre sessões. Consumo em outros aplicativos não entra no cálculo. Em HTTP 429 durante geração em rotas terminadas em :free ou -free, o Lume respeita Retry-After ou aguarda 61 s, com até duas novas tentativas. Esperas de 600 s ou mais encerram a etapa.

## Projetos e privacidade

Use o nome do projeto na barra superior para criar e alternar projetos, editar a memória enviada ao modelo e revisar permissões. O botão + importa arquivos, abre o editor e baixa o projeto. Limites por projeto de 1.200 arquivos, 24 MiB cada e 128 MiB no total. Até três imagens por mensagem, de até 2 MiB cada. O editor de texto trabalha com até 512 kB. Há 25 entradas para desfazer e até oito checkpoints de arquivos por projeto. Restaurar arquivos não altera o que já foi publicado em serviços externos.

As ferramentas do modelo trabalham só na pasta ativa. O projeto Principal usa ~/Lume. Outros projetos ficam em subpastas protegidas de ~/Lume/.projetos. Não há shell de uso geral. São bloqueados caminhos absolutos, arquivos ocultos e links. O aplicativo, os perfis compartilhados, as chaves e o banco de conversas ficam em ~/.lume, fora do alcance dessas ferramentas. A interface escuta em 127.0.0.1. O isolamento é aplicado pelo aplicativo. Outros programas com os mesmos direitos do Termux podem ler os dados locais, que não são cifrados pelo Lume. A rede do Android continua funcionando para os demais aplicativos.

O provedor recebe mensagens, memória, anexos e resultados de ferramentas. A filtragem de credenciais cobre chaves cadastradas e alguns padrões comuns. Ela não reconhece todo dado pessoal ou sensível. Não importe segredos nem cole credenciais no chat. Mantenha backups e exportações privadas. Use modelos e servidores confiáveis.

Nos perfis personalizados configure Chamadas por minuto. A cota inicial é 30 e a do servidor SandBase não ultrapassa 30. Contas externas podem compartilhar limites que o painel não conhece. Configure o mesmo valor em perfis do mesmo servidor. Medir latência faz uma chamada real de teste e pode gerar cobrança. A duração em ms das ferramentas inclui esperas por aprovação. Valores com + indicam o instante desde o início da tarefa.

## Roblox

Use **Roblox → Criar jogo local**. O Pomar das Ilhas gera um RBXLX com scripts de servidor e interface, além de um ZIP com a configuração do Rojo. O cenário surge ao iniciar o servidor. Abra o mapa no Studio e entre em Play. Para verificar a concorrência, teste com dois clientes. Colha frutas, entregue dez no centro para receber um ovo e troque cristais por melhorias. Há cinco biomas, 45 árvores e safra dupla rotativa. A opção de salvar progresso começa desligada. Teste DataStore em uma cópia privada antes de liberar acesso à API. O exemplo de salvamento não implementa bloqueio de sessões distribuídas.

O modelo pode personalizar o mapa gerado. O botão Hierarquia mostra um inventário de instâncias do XML. Em binário, lista os scripts disponíveis. Validar verifica a estrutura. Economia calcula um exemplo para dois jogadores com as regras originais, sem executar o jogo. O editor de Luau tem triagem textual. Confirme a execução no Studio antes de publicar. A geração local não usa a chave Open Cloud.

Crie um projeto dedicado. Em Roblox, informe os IDs e uma chave Open Cloud com os menores escopos possíveis. Comece por Ler experiência. Habilite Ações Roblox em Projetos apenas quando quiser que a IA proponha chamadas. A chave é anexada pelo serviço local ao destino Roblox. Cada ação do agente exige aprovação. A leitura de configurações de teste, a gravação no DataStore LumeTest, a execução Luau na nuvem e os logs são exclusivos do painel manual. Revise o código de um mapa antes de publicar. Teste primeiro em uma cópia privada.

O painel oferece operações de mapa, imagens, passes, produtos e mensagens. A disponibilidade depende dos escopos e da API. A publicação exige que o mapa atual seja baixado e salvo em backup privado. Baixar mapa também coloca uma cópia na pasta de trabalho. Examine scripts para remover informações privadas antes de ativar a leitura pela IA. O editor aceita Source textual de RBXLX e parte dos mapas binários RBXL, inclusive blocos LZ4 e Zstandard. A edição salva um checkpoint. O botão Criar lobby gera um exemplo de servidor reservado em Luau para adaptar no jogo.

Repositórios disponíveis para consulta e exportação de testes

- https://github.com/Intelfy-Co/rbx-headless
- https://github.com/TabooHarmony/roblox-headless-renderer

Quando faltam os executáveis compatíveis e o isolamento com Bubblewrap no Linux, o painel gera um ZIP para testar em outro computador. Ele inclui a cópia do mapa. Não publique esse pacote. Os motores não são instalados automaticamente.

## Blender e vídeo

Em 3D, toque em **Gerar árvore** para ver um exemplo de galhos, raízes e folhas. Arraste para girar, use o controle de zoom e escolha GLB, OBJ ou pacote Blender. O editor de cenas também aceita malhas com points e faces, coordenadas XYZ, Z para cima, rotações em graus e cores #RRGGBB. Há um teto de 26 mil faces. Para o agente, use “Crie arvore com densidade 5 e semente 17. Anexe o GLB e depois gere PNG e MP4 com blender”.

Se houver um Blender nativo, o Lume o usará. No Termux, `lume install blender` também pode preparar um Debian trixie dedicado via proot-distro com o pacote Blender. Deixe espaço livre e use Wi-Fi. A verificação inicial exige 2,2 GiB livres. O tamanho final e a compatibilidade dependem do dispositivo e do repositório. Não é necessário um desktop gráfico. O script fixo no pacote gera o .blend e renderiza com Cycles via CPU. Para um giro de três segundos, use também `lume install video`. O aplicativo limita o render a uma operação por vez. PRoot não substitui isolamento do sistema operacional. Os agentes não escolhem comandos de shell.

Se o motor estiver indisponível, baixe a exportação Blender e use seu guia em um computador. O pacote acompanha malhas e um conversor fixo. Use apenas saídas de confiança.

## Comandos

    lume agents            Estado das tarefas no terminal, inclusive em outra sessão
    lume resume            Abre o painel para retomar tarefas
    lume install blender   Prepara o motor 3D opcional
    lume install video     Confere e instala FFmpeg se faltar
    lume install avisos    Confere o cliente Termux:API
    lume repair            Repara dependências básicas ausentes
    lume chat              Chat no terminal
    lume manual            Exibe o link local
    lume chave             Configura a chave SandBase em campo oculto
    lume modelos           Consulta o catálogo
    lume modelo ID         Seleciona um modelo
    lume limite            Mostra a cota local
    lume projeto Nome      Cria ou seleciona o projeto
    lume backup            Cria checkpoint de arquivos
    lume restore           Lista checkpoints
    lume restore NOME      Restaura arquivos após confirmação
    lume roblox config     Configura o projeto ativo
    lume blender           Verifica o motor
    lume blender cena.json glb
    lume status
    lume doctor
    lume teste
    lume ajuda

## Atualizar

Feche o painel com Ctrl+C. O modo por hash usa a origem pública registrada no instalador, sem credenciais GitHub. O Lume consulta VERSION na branch main. Havendo uma versão superior, exige o SHA-256 do **ZIP** da versão recebido por um canal confiável. Não use o hash do instalador .sh. Sem o valor correto a atualização é cancelada. O programa testa o pacote antes de ativá-lo.

    lume update status
    lume update check
    lume update sha256 HASH_DO_ZIP
    lume update
    lume update rollback

A reversão troca o aplicativo com a cópia anterior compatível da série 2 ou 3. A base de dados permanece no aparelho. Não instale a versão 1 sobre essa base.

### Canal assinado opcional

O canal assinado tem prioridade sobre o modo por hash. Só use `lume update init DONO/Lume` sem chave pública se for o mantenedor, no aparelho onde a chave de assinatura ficará guardada. No repositório já existente, publique a versão instalada com `lume release`. É necessário o GitHub CLI conectado com permissão para criar releases. O Lume verifica o conjunto de fontes contra o resumo gravado na compilação. Revise o código antes de compilar. Guarde uma cópia privada de ~/.lume/release-private.pem. Nunca envie essa chave para o repositório.

Outros aparelhos devem receber uma chave pública conferida por via independente com `lume update init DONO/Lume CHAVE_PUBLICA_BASE64`. Use `lume update key` no mantenedor para obter a chave pública. Cada atualização assinada verifica canal, assinatura, versão, tamanho e SHA-256. Para transferência offline use `lume update sign` e, no destino com canal assinado, `lume update offline PASTA`.

### Compilar

Atualize VERSION e a constante VERSION de releases.py e execute `python -I build.py` no diretório de fontes revisados. Rode `python -I Lume-3.zip teste`. O repositório pode conter pacotes anteriores por compatibilidade. Use a versão mais recente.
