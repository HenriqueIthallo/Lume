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

