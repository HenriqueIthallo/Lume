# Lume 3.0.5 para Termux

Agentes paralelos, chat com streaming, criação de jogos Roblox e modelos 3D no navegador do celular.

[Instalador](./Lume-3.sh?raw=true) · [ZIP do aplicativo](./Lume-3.zip?raw=true) · [Guia e comandos](LEIA-ME.md)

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

Quem já tem a versão 3.0.0 com a origem configurada pode fechar o painel com Ctrl+C e usar `lume update`. Informe o SHA-256 do ZIP fornecido pelo mantenedor. Para configurar a origem pública pela primeira vez, use `lume update source DONO/Lume` com o nome da conta no lugar de DONO.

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
