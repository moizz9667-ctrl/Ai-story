; Inno Setup 6 script for StoryClip AI
; Compile with:  ISCC.exe installer\setup.iss
; Requires Inno Setup 6: https://jrsoftware.org/isdl.php

#define MyAppName      "StoryClip AI"
#define MyAppVersion   "1.0.0"
#define MyAppPublisher "StoryClip AI"
#define MyAppURL       "https://github.com/moizz9667-ctrl/Ai-story"
#define MyAppExeName   "StoryClipAI.exe"
#define MyAppID        "{{8F3A1C2B-4D5E-6F70-A8B9-C0D1E2F34567}"

[Setup]
AppId={#MyAppID}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}/issues
AppUpdatesURL={#MyAppURL}/releases
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
; Output
OutputDir=..\dist\installer
OutputBaseFilename=StoryClipAI_Setup_v{#MyAppVersion}
SetupIconFile=..\assets\icons\app.ico
; Compression (maximum)
Compression=lzma2/ultra64
SolidCompression=yes
LZMAUseSeparateProcess=yes
LZMANumBlockThreads=4
; Appearance
WizardStyle=modern
WizardResizable=yes
; Requirements
MinVersion=10.0.17763
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
; Misc
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName}
VersionInfoVersion={#MyAppVersion}
VersionInfoCompany={#MyAppPublisher}
VersionInfoDescription={#MyAppName} Installer
VersionInfoCopyright=Copyright (C) 2024 {#MyAppPublisher}
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon";     Description: "Create a &desktop shortcut";      GroupDescription: "Additional icons:"; Flags: unchecked
Name: "startupicon";     Description: "Launch {#MyAppName} at &startup"; GroupDescription: "Additional icons:"; Flags: unchecked

[Files]
; Main application folder (from PyInstaller one-folder build)
Source: "..\dist\StoryClipAI\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}";                     Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Uninstall {#MyAppName}";           Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}";               Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon
Name: "{userstartup}\{#MyAppName}";               Filename: "{app}\{#MyAppExeName}"; Tasks: startupicon

[Run]
Filename: "{app}\{#MyAppExeName}"; \
  Description: "Launch {#MyAppName}"; \
  Flags: nowait postinstall skipifsilent; \
  WorkingDir: "{app}"

[UninstallRun]
Filename: "{cmd}"; Parameters: "/C taskkill /IM {#MyAppExeName} /F"; Flags: runhidden; RunOnceId: "KillApp"

[UninstallDelete]
Type: filesandordirs; Name: "{app}"
Type: dirifempty;     Name: "{userappdata}\StoryClipAI"

[Code]
// Show a friendly finish page message
procedure CurPageChanged(CurPageID: Integer);
begin
  if CurPageID = wpFinished then
    WizardForm.FinishedLabel.Caption :=
      'StoryClip AI has been installed.' + #13#10 + #13#10 +
      'You will need:' + #13#10 +
      '  • An Anthropic API key (claude.ai/settings/api-keys)' + #13#10 +
      '  • FFmpeg on your PATH or in the app folder' + #13#10 + #13#10 +
      'Open the app and go to AI Settings to enter your API key.';
end;
