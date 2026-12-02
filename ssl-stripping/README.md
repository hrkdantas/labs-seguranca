# SSL Stripping (ARP spoofing + sslstrip)

Lab da disciplina de Segurança da Informação (Prof. Ramon Fontes).

## A ideia

Quando alguém digita um endereço sem o `https://`, o navegador costuma fazer o primeiro pedido em HTTP, sem criptografia, e só depois o site redireciona pra HTTPS. O SSL stripping se aproveita desse primeiro instante.

O atacante se coloca no meio da conversa entre a vítima e a internet. Com o site, ele fala HTTPS normalmente. Com a vítima, ele entrega a página em HTTP puro e troca todos os links `https://` por `http://`, pra ela nunca ser levada pro modo seguro. Pra vítima a página parece igual, só falta o cadeado. Quando ela faz login, o usuário e a senha passam em texto puro pelo atacante.

A defesa é o **HSTS** (cabeçalho `Strict-Transport-Security`). Com ele, o site avisa o navegador: "aqui é só HTTPS, nunca HTTP". Aí o navegador se recusa a abrir a versão sem cadeado e o ataque não funciona.

## A rede

Três máquinas ligadas num switch, criadas pelo [`lab_sslstripping.py`](lab_sslstripping.py):

| Máquina | IP | Papel |
| --- | --- | --- |
| alice | 10.200.0.1 | A vítima, que navega pelo Firefox |
| chuck | 10.200.0.2 | O atacante (MAC 00:00:00:00:00:02) |
| nat0 | 10.200.0.3 | O gateway, a saída pra internet |

As duas máquinas usam a imagem `ramonfontes/seguranca`, que já tem o `arpspoof` e o sslstrip na pasta `/sslstrip`. O script também liga o `ip_forward` no chuck, pra ele repassar o tráfego e a internet da alice não cair durante o ataque.

```bash
sudo docker pull ramonfontes/seguranca
sudo mn -c
sudo python lab_sslstripping.py
```

## 1. Antes do ataque

No `containernet>`:

```
alice ping -c 3 8.8.8.8
alice arp -n
```

O ping funciona, e na tabela ARP da alice o gateway (10.200.0.3) aparece com o MAC verdadeiro dele. No meu caso era `da:d1:38:21:d2:57`. Vale anotar esse MAC, porque é ele que vai mudar.

## 2. ARP spoofing: colocando o chuck no meio

O ARP é como as máquinas da rede descobrem qual MAC tem qual IP. O `arpspoof` fica mandando respostas falsas pra enganar os dois lados. Precisa de duas janelas do chuck (no `containernet>`, `xterm chuck` abre uma janela nova):

Janela 1, mentindo pra alice que o chuck é o gateway:
```bash
arpspoof -i chuck-eth0 -t 10.200.0.1 10.200.0.3
```

Janela 2, mentindo pro gateway que o chuck é a alice:
```bash
arpspoof -i chuck-eth0 -t 10.200.0.3 10.200.0.1
```

As duas ficam soltando linhas sem parar, que é o chuck repetindo a mentira. Não pode fechar nenhuma.

De volta no `containernet>`:
```
alice arp -n
```
Agora o 10.200.0.3 aparece com o MAC `00:00:00:00:00:02`, que é o do chuck. A alice acha que o chuck é o gateway, e tudo que ela manda pra internet passa por ele.

## 3. Desviando a navegação pro sslstrip

Numa terceira janela do chuck:

```bash
iptables -t nat -A PREROUTING -p tcp --destination-port 80 -j REDIRECT --to-port 8080
cd /sslstrip
python2 sslstrip.py -l 8080 -w sslstrip.log
```

O `iptables` pega todo tráfego que chega indo pra porta 80 (HTTP) e joga pra porta 8080, onde o sslstrip está escutando. O `-w sslstrip.log` salva tudo que ele capturar.

## 4. A vítima navegando

No `containernet>`:
```
alice firefox
```

Aqui eu travei. Na primeira tentativa a página abriu com `https://` e cadeado, e o log ficou vazio. O motivo: o Firefox novo tem o modo "HTTPS-First", que tenta HTTPS sozinho mesmo quando você digita `http://`. E como a regra do iptables só desvia a porta 80, o tráfego HTTPS (porta 443) passou por fora do sslstrip.

Pra simular um navegador que ainda aceita HTTP, desliguei isso no Firefox da alice. Em `about:config`, deixei como `false`:

- `dom.security.https_only_mode`
- `dom.security.https_first`

Isso mostra uma coisa interessante: os navegadores atuais já atrapalham bastante esse ataque.

Depois disso, acessei a página de login digitando o endereço com `http://`. A página carregou sem cadeado, e fiz login com dados **inventados** (usuário `teste@teste.com`, senha `senha123`). Nunca use senha de verdade nesse teste.

## 5. O resultado

Numa janela do chuck:
```bash
cat /sslstrip/sslstrip.log
```

No log aparecem, em texto puro, o usuário e a senha de teste que eu digitei. Mesmo o site usando HTTPS com o servidor, a parte entre a alice e o chuck foi em HTTP.

## Testando num site real, e o que fiz depois

O roteiro do professor pedia um site real que ainda não tivesse HSTS. Pra descobrir isso, joguei endereços no [securityheaders.com](https://securityheaders.com): ele lista os cabeçalhos de segurança do site, e quando o `Strict-Transport-Security` aparece em vermelho, o site não tem HSTS e pode ser rebaixado pra HTTP.

Encontrei um portal de autenticação de uma instituição de ensino nessa situação e fiz o teste acima nele, sempre com a alice do meu laboratório e com credenciais falsas. Nenhum usuário real foi afetado.

Depois, mandei um e-mail pra equipe de TI da instituição explicando a falha e como corrigir (divulgação responsável). Como até dezembro de 2026 o cabeçalho continuava faltando, **não coloco aqui o nome nem o endereço do site**. Se for reproduzir, use um site feito pra teste, como o `testphp.vulnweb.com`, que tem login em HTTP de propósito.

## Como se proteger

**Quem mantém o site:**
- Mandar o cabeçalho `Strict-Transport-Security: max-age=31536000; includeSubDomains`.
- Colocar o domínio na lista de HSTS preload dos navegadores, pra proteger até a primeira visita.
- Redirecionar qualquer acesso HTTP pra HTTPS.

**Quem usa:**
- Conferir o cadeado antes de digitar senha.
- Deixar o modo "somente HTTPS" do navegador ligado.
- Desconfiar de redes Wi-Fi públicas, que é onde alguém consegue fazer o ARP spoofing.

**Na rede:**
- Switches com Dynamic ARP Inspection ou ferramentas que detectam ARP falso.

## Referências

- [securityheaders.com](https://securityheaders.com)
- OWASP, HTTP Strict Transport Security Cheat Sheet
- Material da disciplina
