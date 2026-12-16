# Lume 2.0 para Termux

Chat móvel e de terminal para trabalhar com IA em um projeto por vez. O servidor roda no aparelho. O provedor escolhido faz a inferência remota.

## Instalação

Encerre a versão antiga com Ctrl+C, baixe o Lume.zip da release em Download e execute no Termux. Na primeira vez, use `termux-setup-storage` se for necessário para ler o arquivo. É possível revogar esse acesso depois. Ajuste o nome se o navegador tiver renomeado o ZIP.

    pkg update -y
    pkg install -y python ca-certificates openssl-tool zstd
    python -I /sdcard/Download/Lume.zip instalar
    lume teste
    lume

O ZIP é o próprio programa, com todo o código-fonte. Não o extraia na pasta de trabalho. A instalação mantém as configurações. A primeira execução migra o histórico e as edições do Lume 1 para o projeto Principal. Não reinstale o Lume 1 sobre a base migrada.

Execute `lume` sempre que quiser abrir o painel. Se o Android não abrir o navegador, use o endereço completo mostrado no Termux. O trecho depois de # dá acesso ao painel, mantenha-o privado. Ctrl+C encerra a sessão. Use um comando por vez.

## Conversa e ferramentas

Escolha um dos 21 perfis ou configure um endpoint HTTPS compatível com Chat Completions. Para SandBase, obtenha a chave em https://www.sandbase.ai/console e digite-a no campo próprio. O ID inicial é `deepseek/deepseek-v4.1-flash:free`. Confira o catálogo, o preço e o suporte do modelo antes de usar outra rota. O Lume nunca troca de modelo automaticamente.

Em Conversa, use o chat. Em Leitura, experimente “Procure os scripts Luau e explique como se comunicam”. Em Agente, tente “Monte um plano, crie uma cena de cristal com base hexagonal e exporte GLB”. O modelo precisa aceitar ferramentas. Leituras compatíveis podem ocorrer em paralelo. Escritas e consultas externas do agente pedem aprovação. O botão Web permite consultar texto de endereços HTTPS públicos com confirmação. Uma página pode conter instruções maliciosas. Revise cada URL e edição.

Acompanhe o texto por streaming, os argumentos das ferramentas, as aprovações e o uso de tokens. A seção de raciocínio ao vivo aparece apenas quando a API envia esse campo. O Lume não salva esse campo no histórico. Em etapas com ferramentas, ele pode voltar ao mesmo provedor para continuar a tarefa. Cache e contagens exatas dependem da API. O símbolo ≈ indica estimativas.

A pausa entra em vigor entre etapas ou ações. A chamada atual pode terminar. Parar não reverte ações já feitas. Cinco ações idênticas seguidas encerram a tarefa. A execução contínua usa 0 em Chamadas por vez. Valores altos podem gerar cobranças. O orçamento em tokens é conferido entre chamadas e uma chamada pode ultrapassá-lo. Com 0, o orçamento fica desativado. O limite de saída solicitado depende do teto real do modelo. O histórico inclui até 20 turnos anteriores dentro do limite de caracteres configurado.

Todas as chamadas locais para api.sandbase.ai compartilham a janela de 30 por 60 segundos, com intervalo mínimo de 2,05 s. O contador persiste entre sessões. Consumo em outros aplicativos não entra no cálculo. Em HTTP 429 durante geração em rotas terminadas em :free ou -free, o Lume respeita Retry-After ou aguarda 61 s, com até duas novas tentativas. Esperas de 600 s ou mais encerram a etapa.

## Projetos e privacidade

Use o nome do projeto na barra superior para criar e alternar projetos, editar a memória enviada ao modelo e revisar permissões. O botão + importa arquivos, abre o editor e baixa o projeto. Limites por projeto de 1.200 arquivos, 24 MiB cada e 128 MiB no total. Até três imagens por mensagem, de até 2 MiB cada. O editor de texto trabalha com até 512 kB. Há 25 entradas para desfazer e até oito checkpoints de arquivos por projeto. Restaurar arquivos não altera o que já foi publicado em serviços externos.

As ferramentas do modelo trabalham só na pasta ativa. O projeto Principal usa ~/Lume. Outros projetos ficam em subpastas protegidas de ~/Lume/.projetos. Não há shell de uso geral. São bloqueados caminhos absolutos, arquivos ocultos e links. O aplicativo, os perfis compartilhados, as chaves e o banco de conversas ficam em ~/.lume, fora do alcance dessas ferramentas. A interface escuta em 127.0.0.1. O isolamento é aplicado pelo aplicativo. Outros programas com os mesmos direitos do Termux podem ler os dados locais, que não são cifrados pelo Lume. A rede do Android continua funcionando para os demais aplicativos.

O provedor recebe mensagens, memória, anexos e resultados de ferramentas. A filtragem de credenciais cobre chaves cadastradas e alguns padrões comuns. Ela não reconhece todo dado pessoal ou sensível. Não importe segredos nem cole credenciais no chat. Mantenha backups e exportações privadas. Use modelos e servidores confiáveis.

## Roblox

Crie um projeto dedicado. Em Roblox, informe os IDs e uma chave Open Cloud com os menores escopos possíveis. Comece por Ler experiência. Habilite Ações Roblox em Projetos apenas quando quiser que a IA proponha chamadas. A chave é anexada pelo serviço local ao destino Roblox. Cada ação do agente exige aprovação. A leitura de configurações de teste, a gravação no DataStore LumeTest, a execução Luau na nuvem e os logs são exclusivos do painel manual. Revise o código de um mapa antes de publicar. Teste primeiro em uma cópia privada.

O painel oferece operações de mapa, imagens, passes, produtos e mensagens. A disponibilidade depende dos escopos e da API. A publicação exige que o mapa atual seja baixado e salvo em backup privado. Baixar mapa também coloca uma cópia na pasta de trabalho. Examine scripts para remover informações privadas antes de ativar a leitura pela IA. O editor aceita Source textual de RBXLX e parte dos mapas binários RBXL, inclusive blocos LZ4 e Zstandard. A edição salva um checkpoint. O botão Criar lobby gera um exemplo de servidor reservado em Luau para adaptar no jogo.

Repositórios disponíveis para consulta e exportação de testes

- https://github.com/Intelfy-Co/rbx-headless
- https://github.com/TabooHarmony/roblox-headless-renderer

Quando faltam os executáveis compatíveis e o isolamento com Bubblewrap no Linux, o painel gera um ZIP para testar em outro computador. Ele inclui a cópia do mapa. Não publique esse pacote. Os motores não são instalados automaticamente.

## Blender

Abra 3D, arraste o exemplo, ajuste o zoom e edite o JSON. Há caixa, esfera, cone, cilindro e toro. Use pos, size e rot com três números, ângulos em graus e Z para cima. A cor usa #RRGGBB. O Lume aceita até 160 objetos. Exporte GLB diretamente ou baixe o pacote Blender com a cena, a malha e o conversor fixo. Para criar .blend e PNG use um computador com Blender 4.x e siga LEIA-ME.txt. Se o programa for detectado localmente, o painel também oferece essas saídas. O Lume não executa scripts Python fornecidos pelo modelo.

## Comandos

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

## Canal de atualização

Somente o proprietário que deseja publicar o código em um NOVO repositório público deve executar os comandos abaixo. Sua conta GitHub e o nome do repositório ficarão visíveis. Use um nome livre. O repositório padrão é Lume. Para outro nome use `lume github OutroNome` na primeira vez.

    pkg install -y gh openssl-tool
    gh auth login --hostname github.com --web
    lume github

Confira o destino e o hash antes de digitar PUBLICAR. O comando cria uma chave Ed25519 local, fixa o canal e envia só os fontes listados do aplicativo, um README baseado no guia e os três arquivos da release. O conteúdo é verificado contra o resumo gravado na compilação. Essa verificação detecta alterações posteriores e não substitui uma auditoria do código antes de compilar. A chave privada em ~/.lume/release-private.pem deve permanecer secreta. Guarde uma cópia privada em local seguro.

Para usar o canal em outro aparelho, confira a chave pública por uma via independente. Use `lume update key` no aparelho original e `lume update init DONO/REPO CHAVE_PUBLICA_BASE64` no segundo. Executar init sem chave pública cria uma chave de mantenedor diferente. Os comandos de publicação e atualização só existem no terminal.

    lume update check
    lume update
    lume update rollback

O atualizador consulta a última release pública, verifica a assinatura do manifesto, o canal, a versão, o tamanho e SHA-256, executa o autoteste e troca o aplicativo. Reinicie com lume. A reversão troca o programa com a cópia anterior compatível da série 2. Os dados continuam no aparelho. O comando não gera versões novas sozinho.

Para preparar uma versão futura, revise os fontes, atualize VERSION e a constante VERSION de releases.py, execute `python -I build.py` em uma pasta separada e confira o ZIP. Teste o pacote antes de instalar. No aparelho mantenedor, `lume release` publica os três arquivos da release da versão instalada no canal configurado. O código atualizado está dentro de Lume.zip. Esse comando não altera a branch. Para transferência offline, use `lume update sign` no mantenedor e `lume update offline PASTA` no destino já configurado.

