# File Inclusion no DVWA (Medium)

Lab da disciplina de Segurança da Informação (Prof. Ramon Fontes), feito em dupla:
Herick Bruno Araujo Dantas de Lima e Marco Antonio Tomaz Belmiro de Souza.

## A ideia

Na página File Inclusion do DVWA tem três links: file1.php, file2.php e file3.php. Quando a gente clica em um, a URL muda só no final:

```
http://mysite.com/vulnerabilities/fi/?page=file1.php
http://mysite.com/vulnerabilities/fi/?page=file2.php
```

O valor depois de `page=` tem cara de nome de arquivo, e trocando ele muda o que aparece na página. Então é ele que decide qual arquivo o servidor abre. E como a URL está no nosso navegador, dá pra escrever o que a gente quiser ali.

Pensa numa loja online em que cada perfume tem a sua página: `?page=perfume1.php`, `?page=perfume2.php`. Se a loja não confere o pedido, dá pra pedir um arquivo que não é perfume nenhum. Foi isso que a gente fez, pedindo o `/etc/passwd`, que é a lista de usuários do Linux.

Escolhemos o Medium porque a gente teve que dar um jeito de passar por um filtro.

## Subindo o ambiente

O script da rede está em [`topologia_dvwa.py`](topologia_dvwa.py). É o mesmo do SQL Injection: o webserver (10.200.0.1, com o DVWA) e o Chuck (10.200.0.2, o atacante).

```bash
sudo docker pull ramonfontes/xss_attack
sudo docker pull ramonfontes/seguranca
sudo mn -c
sudo python topologia_dvwa.py
```

No `containernet>`:

```
chuck firefox http://mysite.com &
```

No DVWA: login `admin` / `password`, **Create / Reset Database**, login de novo, **DVWA Security** em **Medium** e menu **File Inclusion**.

A página mostra um aviso vermelho dizendo que o `allow_url_include` está desligado. Isso só impede incluir arquivo de outro site (RFI). O que a gente faz é ler arquivo do próprio servidor (LFI), então o aviso não atrapalha.

## 1. O normal

Clicando em **file1.php**:

```
File 1
Hello admin
Your IP address is: 10.200.0.2
```

O IP é o do Chuck. O servidor abriu o arquivo que a gente pediu.

## 2. Um arquivo que não aparece nos links

```
http://mysite.com/vulnerabilities/fi/?page=file4.php
```

```
File 4 (Hidden)
Good job!
This file isn't listed at all on DVWA. If you are reading this, you did something right ;-)
```

A página só mostra três links, mas o file4 existe na mesma pasta e abriu. Foi aí que a gente confirmou que o servidor não confere o pedido.

## 3. Subindo pastas (bloqueado no Medium)

```
http://mysite.com/vulnerabilities/fi/?page=../../../../../../../../etc/passwd
```

Cada `../` sobe uma pasta. O site fica em `/var/www/html/vulnerabilities/fi/`, então bastariam 5, mas a gente colocou 8 porque normalmente não se sabe a profundidade, e sobrando não atrapalha: chegando no topo, subir mais não faz nada.

Resultado no Medium: a página fica em branco.

A gente estranhou porque a barra de endereço continuava com os `../`. É que o filtro age lá no servidor, numa cópia do valor, e não mexe no navegador. Ele apaga os `../`, sobra `etc/passwd`, e o servidor procura isso dentro da pasta do site, onde não existe. Esse servidor não mostra mensagem de erro, por isso só fica em branco.

No Low essa mesma URL funciona, então ficou claro que o Medium tem algum filtro contra o `../`.

## 4. Caminho absoluto

```
http://mysite.com/vulnerabilities/fi/?page=/etc/passwd
```

Funcionou. O conteúdo do `/etc/passwd` aparece no topo da página, antes do layout do DVWA, tudo numa linha só. Com **Ctrl+U** (ver código-fonte) ele aparece certinho, um usuário por linha, e dá pra ver que as primeiras 20 linhas são o arquivo e só depois começa o HTML do site:

```
root:x:0:0:root:/root:/bin/bash
daemon:x:1:1:daemon:/usr/sbin:/usr/sbin/nologin
bin:x:2:2:bin:/bin:/usr/sbin/nologin
...
www-data:x:33:33:www-data:/var/www:/usr/sbin/nologin
...
mysql:x:101:101:MySQL Server,,,:/nonexistent:/bin/false
```

O caminho absoluto começa direto do topo (`/`), então não tem `../` pro filtro apagar.

Uma coisa que a gente percebeu depois: o `/etc/passwd` direto também funciona no Low. Então o Medium não ficou mais difícil, ele só bloqueou um caminho e deixou outro aberto.

Sobre o arquivo: ele não tem senhas (o `x` quer dizer que a senha fica no `/etc/shadow`). O primeiro é o root, o administrador do Linux. Os outros são contas de serviço, como o `www-data`, que roda o Apache, e o `mysql`, que roda o banco. O ataque lê os arquivos com a permissão do `www-data`, por isso o `/etc/shadow` não abre.

## 5. Outro jeito: ....//

```
http://mysite.com/vulnerabilities/fi/?page=....//....//....//....//....//etc/passwd
```

Também funcionou. O filtro passa uma vez só: em cada `....//`, ele apaga o `../` do meio, e o que sobra se junta e forma um `../` novo. O próprio filtro monta o que queria bloquear.

Uma vez esse não funcionou pra gente e demorou um pouco pra entender: o nível tinha ficado em Low. No Low não tem filtro pra "consertar" o `....//`, então o servidor procura uma pasta chamada `....` e não acha. Esse truque só funciona por causa do filtro do Medium.

## Por que a falha existe

O código do Medium (botão View Source, no fim da página):

```php
$file = $_GET[ 'page' ];
$file = str_replace( array( "http://", "https://" ), "", $file );
$file = str_replace( array( "../", "..\\" ), "", $file );
```

- A primeira linha pega o que veio depois de `page=`.
- A segunda apaga `http://` e `https://`, pra impedir abrir arquivo de outro site.
- A terceira apaga `../` (Linux) e `..\` (Windows), pra impedir subir pastas.

Depois disso o valor vai direto pra função `include()` do PHP, que abre o arquivo. O filtro é uma lista negra: só bloqueia o que o programador lembrou. Caminho absoluto não está na lista, e como o `str_replace` passa uma vez só, o `....//` também escapa.

## Como corrigir

- Usar lista branca: o site só aceita `file1.php`, `file2.php` e `file3.php` e recusa o resto. A gente testou no nível Impossible, que faz exatamente isso, e todos os ataques deram "ERROR: File not found!".
- Não passar o que o usuário manda direto pro `include()`. Por exemplo, receber `page=1` e o código decidir que isso é o `file1.php`.
- Deixar o `allow_url_include` desligado.
- Não mostrar mensagem de erro técnica pro usuário.
- O usuário do Apache só deve conseguir ler o que o site precisa.

## Referências

- DVWA, File Inclusion (View Source e View Help de cada nível)
- OWASP, File Inclusion / Path Traversal
- Material do capítulo 6 da disciplina
