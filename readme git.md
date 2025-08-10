# 📘 Guia de Versionamento com Git e GitHub (VSCode)

Este guia ajuda você a manter o projeto RFTRADE sincronizado entre seu computador e o GitHub usando o VSCode e Git.

---

## ✅ 1. Inicializar o repositório local no VSCode

1. Abra a pasta `rftrade/` no VSCode
2. Clique no ícone `Source Control` (<> à esquerda)
3. Clique em `Initialize Repository`
4. Vá em `Source Control`, digite uma mensagem (ex: `commit inicial`) e clique em **✓**

> Ou faça via terminal:
```bash
cd rftrade
git init
git add .
git commit -m "commit inicial"
```

---

## 🛠️ 2. Criar o repositório no GitHub

1. Acesse: [https://github.com/new](https://github.com/new)
2. Nome: `rftrade`
3. Marque como **Private** (ou Public)
4. Clique em **Create Repository**
5. Copie a URL HTTPS (ex: `https://github.com/seu_usuario/rftrade.git`)

---

## 🔁 3. Conectar Git local ao GitHub

Se ainda não tiver conectado:
```bash
git remote add origin https://github.com/seu_usuario/rftrade.git
git branch -M main
git push -u origin main
```

Se já existe e deu erro:
```bash
git remote set-url origin https://github.com/seu_usuario/rftrade.git
git push -u origin main
```

---

## 🚀 4. Atualizar repositório futuramente

Após qualquer modificação:
```bash
git add .
git commit -m "sua mensagem"
git push
```

Para baixar mudanças do GitHub:
```bash
git pull
```

---

## ❗ Dicas
- Use `git status` para verificar arquivos modificados
- Use `git log` para ver histórico de commits

---

## 🧠 Extra
Você também pode controlar tudo com o botão `Source Control` no VSCode (ícone `<>`) com commits, staging e push via interface visual.
