# Lume para Termux

Chat móvel com streaming, ferramentas de projeto, integração Roblox e prévia 3D para Blender.

## Instalar ou migrar da versão 1

[Baixar o Lume 2.0.0](./Lume-2.zip?raw=true) · [Guia completo](LEIA-ME.md)

Encerre o Lume com Ctrl+C. Para instalar sem conceder acesso ao armazenamento compartilhado, abra esta página no GitHub, copie a URL do repositório e configure a variável `REPO` com o nome do proprietário e do repositório. Use apenas uma origem de confiança.

```bash
REPO="DONO/Lume"
pkg install -y python ca-certificates openssl-tool zstd curl &&
curl -fLsS "https://raw.githubusercontent.com/$REPO/main/Lume-2.zip" -o "$HOME/Lume-2.zip" &&
echo "6bf372e7c9ae3e0f5dddb99b08046f7e9bcaf56d42ac47a0fe03a3c59e0c621c  $HOME/Lume-2.zip" | sha256sum -c - &&
python -I "$HOME/Lume-2.zip" instalar &&
lume teste &&
lume
```

A partir daí, abra com `lume`. Use `lume doctor` para verificar a instalação. O histórico e as chaves ficam no aparelho, fora da pasta que o modelo pode acessar. O provedor recebe as mensagens, os anexos enviados e o conteúdo retornado pelas ferramentas. Não importe dados confidenciais.

## Atualizações

O ZIP da versão 2.0.0 está na branch principal. O comando `lume update` usa as releases assinadas. Ele requer uma chave pública de confiança e um canal configurado. O proprietário pode iniciar o canal neste repositório existente com `lume update init DONO/Lume`, seguido de `lume release` no Termux com GitHub CLI conectado. Guarde a chave privada fora do projeto. Para outros aparelhos use o comando de inicialização com a chave **pública** conforme o [guia](LEIA-ME.md).

## Desenvolvimento

Na raiz dos fontes, use `python -I build.py` e `python -I Lume-2.zip teste`. O pacote inclui os módulos Python, a interface e a documentação. O Blender é opcional para gerar arquivos .blend e renders. A exportação GLB funciona sem ele.
