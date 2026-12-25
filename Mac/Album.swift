import Foundation
import Photos
import AppKit
import CryptoKit
import ImageIO

func tr(_ nl:String,_ en:String) -> String {
    (Locale.preferredLanguages.first ?? "en").hasPrefix("nl") ? nl : en
}

func syncAlbum(_ name:String,_ folder:URL) throws -> String {
    guard FileManager.default.fileExists(atPath: folder.path) else {return tr("Verbind de fotomap op de NAS opnieuw.","Reconnect the NAS photo folder.")}
    let albums = PHAssetCollection.fetchAssetCollections(with: .album, subtype: .any, options:nil)
    var matches = [PHAssetCollection]()
    albums.enumerateObjects { album,_,_ in
        if album.localizedTitle == name { matches.append(album) }
    }
    guard matches.count == 1 else {return tr("Geen uniek album met deze naam. Controleer Foto’s en Gedeelde albums.","No unique album found. Check Photos and Shared Albums.")}
    let items = PHAsset.fetchAssets(in:matches[0],options:nil)
    let options = PHImageRequestOptions()
    options.isNetworkAccessAllowed = true
    options.isSynchronous = true
    options.deliveryMode = .highQualityFormat
    var added=0, failed=0
    items.enumerateObjects { item,_,_ in
        if item.mediaType != .image {return}
        let hash = SHA256.hash(data: Data(item.localIdentifier.utf8)).map{String(format:"%02x",$0)}.joined()
        let date = DateFormatter()
        date.dateFormat="yyyy-MM-dd"
        let target=folder.appendingPathComponent(date.string(from:item.creationDate ?? Date(timeIntervalSince1970:0))+"-"+hash+".jpg")
        if FileManager.default.fileExists(atPath:target.path) {return}
        autoreleasepool {
            var ok=false
            PHImageManager.default().requestImage(for:item,targetSize:CGSize(width:3840,height:3840),contentMode:.aspectFit,options:options) { image,_ in
                guard let cg=image?.cgImage(forProposedRect:nil,context:nil,hints:nil),
                      let data=NSBitmapImageRep(cgImage:cg).representation(using:.jpeg,properties:[.compressionFactor:0.94]) else {return}
                do {try data.write(to:target,options:.atomic);ok=true} catch {}
            }
            if ok {added+=1} else {failed+=1}
        }
    }
    return tr("\(added) nieuw · \(failed) mislukt · volgende controle over 15 min.","\(added) new · \(failed) failed · next check in 15 min.")
}
class Bridge:NSObject,NSApplicationDelegate {
    var status:NSStatusItem!
    var busy=false
    func applicationDidFinishLaunching(_ notification:Notification) {
        status=NSStatusBar.system.statusItem(withLength:NSStatusItem.variableLength)
        status.button?.title="Frame"
        let menu=NSMenu()
        menu.addItem(withTitle:tr("Album kiezen…","Choose album…"),action:#selector(configure),keyEquivalent:"").target=self
        menu.addItem(withTitle:tr("Nu bijwerken","Update now"),action:#selector(run),keyEquivalent:"").target=self
        menu.addItem(withTitle:tr("Stop","Quit"),action:#selector(NSApplication.terminate(_:)),keyEquivalent:"q")
        status.menu=menu
        PHPhotoLibrary.requestAuthorization(for:.readWrite){ permission in
            DispatchQueue.main.async {
                guard permission == .authorized else {self.message(tr("Geef toegang tot Foto’s in Systeeminstellingen en herstart.","Allow Photos access in System Settings and restart."));return}
                if UserDefaults.standard.string(forKey:"album")==nil {self.configure()} else {self.run()}
                Timer.scheduledTimer(withTimeInterval:900,repeats:true){_ in self.run()}
            }
        }
    }
    func message(_ s:String){status.button?.title="Frame";status.button?.toolTip=s; print(s)}
    @objc func configure(){
        NSApp.activate(ignoringOtherApps:true)
        let box=NSAlert()
        box.messageText=tr("Welk album wil je naar de NAS kopiëren?","Which album should be copied to the NAS?")
        let field=NSTextField(string:UserDefaults.standard.string(forKey:"album") ?? "The Frame")
        field.frame=NSRect(x:0,y:0,width:300,height:24)
        box.accessoryView=field
        box.addButton(withTitle:tr("Kies doelmap…","Select folder…"));box.addButton(withTitle:tr("Annuleer","Cancel"))
        guard box.runModal() == .alertFirstButtonReturn else {return}
        let panel=NSOpenPanel()
        panel.canChooseDirectories=true;panel.canChooseFiles=false
        guard panel.runModal() == .OK,let url=panel.url else {return}
        UserDefaults.standard.set(url.path,forKey:"folder")
        UserDefaults.standard.set(field.stringValue,forKey:"album")
        run()
    }
    @objc func run(){
        guard !busy,let name=UserDefaults.standard.string(forKey:"album"),let path=UserDefaults.standard.string(forKey:"folder") else {return}
        busy=true;status.button?.title="Frame …"
        DispatchQueue.global(qos:.utility).async {
            let result=(try? syncAlbum(name,URL(fileURLWithPath:path))) ?? tr("Kopiëren mislukt","Copy failed")
            DispatchQueue.main.async {self.busy=false;self.message(result)}
        }
    }
}
let app=NSApplication.shared
let bridge=Bridge()
app.delegate=bridge
app.setActivationPolicy(.accessory)
app.run()
