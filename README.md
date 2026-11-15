# Play Store com microG — SO0G LOS20

Repositório GitLab: https://gitlab.com/cark1245/m10-phonesky-microg
(privado; branches `main` e `m10-phonesky-20261115`).

Solicitação: instalar a Play Store no tablet com microG existente.
Serial: 170221205620116. Android 13, Magisk31.1, SELinux Enforcing.

Estado inicial: microG Services 0.3.18.252432 (252432036), instalado em
userdata; sem com.android.vending nem com.google.android.gsf. A ROM tem
spoofing restrito aos pacotes assinados pelo certificado oficial microG.

APK Phonesky recuperado da imagem A10 preservada neste host; corresponde
à versão 54.1.11-29 [0] [PR] 1016840738, 112207872 bytes, também listada
no APKMirror em 11/11/2026. `apksigner` validou a assinatura v3 e SourceStamp.
Certificado Google SHA-256:
`f0fd6c5b410f25cb25c3b53346c8972fae30f8ee7411df910480ad6b2d60db83`.
APK SHA-256:
`eb44d1c3754fb8c82c60dedccf2228662811e0d821e689e93532dd81b52b962f`.

## Instalação concluída

A instalação comum do APK revelou o mesmo requisito privilegiado observado
na GSI anterior: MANAGE_USERS/CREATE_USERS para consultar os usuários.
Foi preparado e instalado o módulo Magisk **m10_phonesky**, contendo:

- APK original em `system/priv-app/Phonesky/Phonesky.apk`;
- 22 bibliotecas nativas ARM/ARM64 extraídas do APK assinado;
- allowlist correspondente às permissões privilegiadas solicitadas e
  disponíveis no A13, incluindo MANAGE_USERS e INSTALL_PACKAGES;
- denials explícitos opcionais conforme a integração microG para
  PACKAGE_VERIFICATION_AGENT, READ_PRIVILEGED_PHONE_STATE e
  SEND_SMS_NO_CONFIRMATION.

Módulo habilitado em `/data/adb/modules/m10_phonesky`. Seus 25 arquivos foram
conferidos por SHA-256. Nenhum framework ou APK microG foi substituído.

Para ativar na sessão corrente, foram montados os arquivos em tmpfs/bind
e reiniciado o framework. O primeiro bind simples não propagava os mounts
filhos; o script foi corrigido para `busybox mount -o rbind`. Todos os
diretórios originais de priv-app e arquivos de permissões foram conferidos
antes do restart. A partição system permaneceu somente leitura.

## Resultado

- Play Store **54.1.11-29 [0] [PR] 1016840738**, versionCode 85411120.
- PackageManager: SYSTEM/UPDATED_SYSTEM_APP/PRIVILEGED.
- MANAGE_USERS, INSTALL_PACKAGES e DELETE_PACKAGES concedidas.
- A Play Store concluiu a preparação de idioma e abriu o catálogo em pt-BR
  com a conta Google já configurada no microG.
- Sem novo crash fatal da Play Store depois da integração.
- microG **0.3.18.252432** preservado; inode/UID CE continuam `27972 10156`.
- SELinux Enforcing, Magisk31.1 e os binds temporários da câmera preservados.

Validação: `installed-verification.json` (15 verificações aprovadas),
`playstore-current.png`, `playstore-final-package.txt` e logs de abertura.
A inicialização por restart do framework foi testada. A montagem automática
do módulo no próximo boot completo ainda não foi exercitada. Download de
outro aplicativo pela loja não foi executado nesta etapa.

## Reboot completo confirmado

Depois do reboot solicitado pelo Magisk, o módulo montou automaticamente
o APK, bibliotecas e XML. A Play Store manteve SYSTEM/PRIVILEGED e as
permissões MANAGE_USERS/INSTALL_PACKAGES. A loja se atualizou para a variante
**54.1.11-31 [0] [PR] 1016840738**, versionCode 85411130, com splits próprios.

O usuário inicialmente relatou que não abria. O buffer de crash estava vazio,
os processos estavam rodando e logo depois ele confirmou:
**“agora abriu normal, acho que só não tava responsivo”**.
Não foi necessário alterar o módulo depois do reboot. A persistência está
confirmada; os registros anteriores ficam como histórico do primeiro teste.
