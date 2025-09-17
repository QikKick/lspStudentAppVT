# Gyvavimo ciklo analizės programos diegimo ir naudojimo instrukcija

## Kas tai
Gyvavimo ciklo analizės programa yra nešiojama („portable“) Windows programa.  
- Diegti nereikia  
- Python nereikalingas  

Tai PyInstaller „one-folder“ leidinys – viskas sudėta į `LCAApp\`.  

---

## Įdiegimas

1. **Atsisiųskite programos failus**  
   > **Svarbu:** neišardykite struktūros. Aplanke turi būti:
   - `LCAApp.exe`  
   - `LCAApp.kv`  
   - `data/` katalogas  

2. **Paleidimas**  
   - Atidarykite `LCAApp` aplanką  
   - Dukart spustelėkite `LCAApp.exe`

   Jei pasirodo *Windows SmartScreen*:  
   - Spauskite **More info**  
   - Spauskite **Run anyway**  

   > Programa nepasirašyta, bet saugi.  
   > Mokyklos / įmonės kompiuteriuose gali tekti IT skyriui įtraukti į išimtis.  

3. **Internetas**  
   - Programa veiks ir be interneto ryšio.  
   - Iš anksto įrašytos vietovės – veikia be interneto.  
   - Funkcija „Kita…“ (adresų paieškai) reikalauja interneto (OpenStreetMap koordinatės).  

---

## Reikalavimai
- Windows 10 arba 11 (64-bit)  
- 150 MB laisvos vietos diske  
- Internetas – tik jei naudojama „Kita…“ vietovė  

---

## Trikčių šalinimas

### 1. Klaida:  
`No such file or directory: 'LCAApp.kv'` arba neranda `materials.json`.  
- Paleidžiamasis failas **turi būti tame pačiame aplanke kaip ir kiti failai** (`LCAApp.exe`, `LCAApp.kv`, `data/`).  
- Visada paleiskite EXE **iš LCAApp aplanko**.  

### 2. Langas akimirksniu užsidaro
- Paleiskite programą iš konsolės, kad matytumėte klaidą:  
  1. `Shift + dešinį mygtuką` → *Open PowerShell window here*  
  2. Vykdykite:  
     ```powershell
     .\LCAApp.exe
     ```

### 3. Grafikos / OpenGL klaidos
- Atnaujinkite vaizdo plokštės tvarkykles.  
- Jei kompiuteris senas – naudokite ANGLE (Direct3D) leidinį.  

### 4. SmartScreen blokuoja
- Spauskite **More info** → **Run anyway**.  

---

## Pašalinimas
1. Uždarykite programą  
2. Ištrinkite `LCAApp` aplanką ir visus šaukinius  

---

## IT skyriui

- **Grafika:** Kivy/SDL2 (OpenGL).  
- Senoms vaizdo plokštėms galima paruošti ANGLE (Direct3D) leidinį.  
- Programa rašo į darbinį aplanką (`last_comparison.json`) – naudokite katalogus, kur naudotojas turi rašymo teises (`Desktop`, `Documents`).  

### Powershell fragmentas šaukinio sukūrimui
```powershell
$ws = New-Object -ComObject WScript.Shell
$lnk = $ws.CreateShortcut("$([Environment]::GetFolderPath('Desktop'))\LCAApp.lnk")
$lnk.TargetPath = "$PSScriptRoot\LCAApp.exe"
$lnk.WorkingDirectory = "$PSScriptRoot"
$lnk.Save()
