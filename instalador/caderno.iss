; Instalador do caderno-krita. Gere com: .\instalador\gerar.ps1
; Para testar sem tocar no Krita de verdade: /krita=<pasta> /kritarc=<arquivo>
#ifndef Versao
  #error Informe a versao com /DVersao=x.y.z (use gerar.ps1)
#endif

[Setup]
AppId={{6F0C1E55-3B8A-4F5E-9B61-2C7D4A9E1F30}
AppName=Caderno para Krita
AppVersion={#Versao}
AppPublisher=lucas-de-F
AppPublisherURL=https://github.com/lucas-de-F/caderno-krita
DefaultDirName={localappdata}\Programs\caderno-krita
DisableDirPage=yes
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
LicenseFile=..\LICENSE
OutputDir=..\dist
OutputBaseFilename=caderno-krita-{#Versao}-setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "pt"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Messages]
pt.FinishedLabelNoIcons=O plugin foi instalado e ativado. Abra o Krita.
pt.FinishedLabel=O plugin foi instalado e ativado. Abra o Krita.

[Files]
Source: "..\plugin\kritacaderno\*.py"; DestDir: "{code:PastaKrita}\pykrita\kritacaderno"; Flags: ignoreversion
Source: "..\plugin\kritacaderno.desktop"; DestDir: "{code:PastaKrita}\pykrita"; Flags: ignoreversion
Source: "..\plugin\kritacaderno.action"; DestDir: "{code:PastaKrita}\actions"; Flags: ignoreversion
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion

[InstallDelete]
Type: filesandordirs; Name: "{code:PastaKrita}\pykrita\kritacaderno\__pycache__"

[Code]
const
  ATRIBUTO_ATALHO = $400;  { junction ou link }
  CHAVE = 'enable_kritacaderno=';

var
  { lidos no começo da desinstalação: no fim dela o Inno já apagou o que guardou }
  KritaInstalado, RcInstalado: String;

function PastaKrita(Param: String): String;
begin
  Result := ExpandConstant('{param:krita|{userappdata}\krita}');
end;

function ArquivoRc: String;
begin
  Result := ExpandConstant('{param:kritarc|{localappdata}\kritarc}');
end;

procedure RegisterPreviousData(PreviousDataKey: Integer);
begin
  SetPreviousData(PreviousDataKey, 'krita', PastaKrita(''));
  SetPreviousData(PreviousDataKey, 'kritarc', ArquivoRc);
end;

function KritaAberto: Boolean;
var
  Codigo: Integer;
begin
  Result := Exec(ExpandConstant('{cmd}'), '/C tasklist /FI "IMAGENAME eq krita.exe" | find /I "krita.exe"',
                 '', SW_HIDE, ewWaitUntilTerminated, Codigo) and (Codigo = 0);
end;

function EsperarKritaFechar: Boolean;
begin
  Result := True;
  while Result and KritaAberto do
    Result := SuppressibleMsgBox('Feche o Krita para continuar.', mbError, MB_RETRYCANCEL, IDCANCEL) = IDRETRY;
end;

function EhAtalho(Caminho: String): Boolean;
var
  Achado: TFindRec;
begin
  Result := False;
  if FindFirst(Caminho, Achado) then
  try
    Result := Achado.Attributes and ATRIBUTO_ATALHO <> 0;
  finally
    FindClose(Achado);
  end;
end;

{ instalação feita pelo instalar.ps1: a pasta é um atalho para o código-fonte.
  Remove só o atalho, nunca o que está do outro lado. }
procedure RemoverAtalho(Caminho: String);
begin
  if EhAtalho(Caminho) and not RemoveDir(Caminho) then
    RaiseException('Não foi possível remover o atalho ' + Caminho);
end;

{ liga ou desliga o plugin no kritarc sem mexer no resto do arquivo }
procedure Ativar(Arquivo: String; Ligado: Boolean);
var
  Bytes: AnsiString;
  Texto, Valor: String;
  Inicio, Fim: Integer;
begin
  Bytes := '';
  if FileExists(Arquivo) and not LoadStringFromFile(Arquivo, Bytes) then
    RaiseException('Não foi possível ler ' + Arquivo);
  Texto := String(Bytes);
  if Ligado then Valor := 'true' else Valor := 'false';
  Inicio := Pos(CHAVE, Texto);
  if Inicio > 0 then
  begin
    Inicio := Inicio + Length(CHAVE);
    Fim := Inicio;
    while (Fim <= Length(Texto)) and (Texto[Fim] <> #13) and (Texto[Fim] <> #10) do
      Fim := Fim + 1;
    Delete(Texto, Inicio, Fim - Inicio);
    Insert(Valor, Texto, Inicio);
  end
  else if not Ligado then
    exit
  else
  begin
    Inicio := Pos('[python]', Texto);
    if Inicio > 0 then
      Insert(#13#10 + CHAVE + Valor, Texto, Inicio + Length('[python]'))
    else
      Texto := Texto + #13#10 + '[python]' + #13#10 + CHAVE + Valor + #13#10;
  end;
  if not SaveStringToFile(Arquivo, AnsiString(Texto), False) then
    RaiseException('Não foi possível gravar ' + Arquivo);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Result := '';
  if (ExpandConstant('{param:krita|}') = '') and not EsperarKritaFechar then
    Result := 'O Krita precisa estar fechado.'
  else
    RemoverAtalho(PastaKrita('') + '\pykrita\kritacaderno');
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
    Ativar(ArquivoRc, True);
end;

function InitializeUninstall: Boolean;
begin
  KritaInstalado := GetPreviousData('krita', '');
  RcInstalado := GetPreviousData('kritarc', '');
  { pasta diferente da padrão só existe em teste }
  Result := (KritaInstalado <> ExpandConstant('{userappdata}\krita')) or EsperarKritaFechar;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Plugin: String;
begin
  { sem saber onde instalou, não mexe em nada além do que o próprio Inno registrou }
  if KritaInstalado = '' then
    exit;
  Plugin := KritaInstalado + '\pykrita\kritacaderno';
  if CurUninstallStep = usUninstall then
  begin
    RemoverAtalho(Plugin);
    Ativar(RcInstalado, False);
  end;
  if (CurUninstallStep = usPostUninstall) and not EhAtalho(Plugin) then
  begin
    { o que o Krita gerou ao usar o plugin; RemoveDir só apaga pasta vazia }
    DelTree(Plugin + '\__pycache__', True, True, True);
    RemoveDir(Plugin);
  end;
end;
