# Labs de Segurança da Informação

Aqui estão os laboratórios que fiz na disciplina de Segurança da Informação, com o professor Ramon Fontes, no BTI do IMD/UFRN. Em cada um, peguei uma vulnerabilidade conhecida, explorei num ambiente de teste e anotei tudo: os comandos, o que apareceu na tela, por que a falha existe e como corrigir.

Comecei esses labs sem saber quase nada de pentest, então os READMEs mostram também onde eu travei e como resolvi. Acho que isso ajuda quem for tentar reproduzir.

Importante: tudo foi feito num laboratório isolado, numa rede virtual montada com Mininet-WiFi/Containernet e contêineres Docker que já vêm vulneráveis de propósito, feitos para estudo. Nada aqui foi usado contra sistema de verdade.

## Os labs

| Lab | O que é | Ferramentas | O que eu tirei disso |
| --- | --- | --- | --- |
| [Samba Symlink Traversal](samba-symlink-traversal/) | CVE-2010-0926. Um compartilhamento do Samba aberto pra escrita segue atalhos que apontam pra fora da pasta | nmap, Metasploit, smbclient | Uma configuração errada expõe o sistema inteiro. Mas as permissões do Linux ainda seguraram o /etc/shadow |
| [SQL Injection](dvwa-sql-injection/) | DVWA, níveis Low e Medium. O que o usuário digita vai parar dentro da consulta SQL | Firefox, Inspecionar | Bloquear aspas e travar o campo no navegador não resolve. O que resolve é consulta parametrizada |
| [SSL Stripping](ssl-stripping/) | Ataque man-in-the-middle: com ARP spoofing, o atacante fica no meio e entrega a página em HTTP em vez de HTTPS | arpspoof, iptables, sslstrip | Sem HSTS, a senha passa em texto puro. Achei um site real sem essa proteção e avisei a equipe de TI responsável |
| [File Inclusion](dvwa-file-inclusion/) | DVWA, nível Medium. O parâmetro `page` da URL decide qual arquivo o servidor abre | Firefox | Filtro que tenta apagar o que é perigoso sempre deixa passar alguma coisa. O certo é aceitar só o que é permitido |

## Como o ambiente funciona

Em todos os labs a rede é a mesma ideia: um switch ligando as máquinas, cada uma num contêiner Docker. O alvo fica no IP 10.200.0.1 e o atacante, que se chama Chuck, no 10.200.0.2. No SSL Stripping entra também um gateway (10.200.0.3), que dá acesso à internet. Pra rodar, precisa de Ubuntu 22.04 ou mais novo, Docker e o [Containernet](https://github.com/ramonfontes/containernet).

| Lab | Imagem do alvo | Script da rede |
| --- | --- | --- |
| Samba Symlink Traversal | `ramonfontes/vulnerable` | [`topologia.py`](samba-symlink-traversal/topologia.py) |
| SQL Injection | `ramonfontes/xss_attack` | [`topologia_dvwa.py`](dvwa-sql-injection/topologia_dvwa.py) |
| File Inclusion | `ramonfontes/xss_attack` | [`topologia_dvwa.py`](dvwa-file-inclusion/topologia_dvwa.py) |
| SSL Stripping | `ramonfontes/seguranca` (a vítima, alice) | [`lab_sslstripping.py`](ssl-stripping/lab_sslstripping.py) |

O Chuck usa sempre a imagem `ramonfontes/seguranca`. A `xss_attack` tem esse nome, mas é o DVWA inteiro, com todas as vulnerabilidades. Isso me confundiu no começo.

## Referências

- [Material da disciplina](https://github.com/ramonfontes/network-security)
- [DVWA](https://github.com/digininja/DVWA)
- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
