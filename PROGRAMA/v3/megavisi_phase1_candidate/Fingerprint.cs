using System;
using System.Drawing;
using System.IO;
using System.Security.Cryptography;
public static class Fingerprint {
 public static string Exact(string path) {
  using (var f = File.OpenRead(path)) using (var sha=SHA256.Create()) return BitConverter.ToString(sha.ComputeHash(f)).Replace("-", "");
 }
 public static ulong Visual(string path) {
  using(var im = new Bitmap(path)) using(var scaled=new Bitmap(im,9,8)) {
   ulong bits=0;
   for(int y=0;y<8;y++) for(int x=0;x<8;x++) {
    Color a=scaled.GetPixel(x,y),b=scaled.GetPixel(x+1,y);
    int ga=a.R*299+a.G*587+a.B*114,gb=b.R*299+b.G*587+b.B*114;
    bits=(bits<<1) | (ga>gb?1UL:0UL);
   }
   return bits;
  }
 }
 public static int Distance(ulong a,ulong b) { ulong x=a^b;int n=0;while(x!=0){x&=x-1;n++;}return n; }
}
