using System;using System.IO;using System.Drawing;using System.Collections.Generic;using System.Linq;
public sealed class Picture { public string Path,Sha; public ulong Hash; public long Size; public int Width,Height; public override string ToString(){return System.IO.Path.GetFileName(Path);} }
public sealed class Group { public List<Picture> Items=new List<Picture>();public Picture Keeper;public bool Exact; public override string ToString(){return Items.Count+" itens | "+(Exact?"exatos":"similares");} }
public static class Engine{
 public const int MaxImages=500;
 static readonly HashSet<string> Ext=new HashSet<string>(new[]{".png",".jpg",".jpeg",".bmp",".gif",".tiff",".tif"},StringComparer.OrdinalIgnoreCase);
 public static List<Picture> Scan(string root,string exclude){
  var p=new List<Picture>();var todo=new Stack<string>();root=Path.GetFullPath(root);todo.Push(root);string excluded=String.IsNullOrWhiteSpace(exclude)?null:Path.GetFullPath(exclude);
  int dirs=0;
  while(todo.Count>0&&p.Count<MaxImages&&dirs<4000){string d=todo.Pop();dirs++;
   if(excluded!=null&&(d.Equals(excluded,StringComparison.OrdinalIgnoreCase)||d.StartsWith(excluded+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase)))continue;
   try{
    if((File.GetAttributes(d)&FileAttributes.ReparsePoint)!=0)continue;
    foreach(string file in Directory.EnumerateFiles(d)){if(p.Count>=MaxImages)break;try{
     var fi=new FileInfo(file);if(!Ext.Contains(fi.Extension)||fi.Length>32*1024*1024||(fi.Attributes&FileAttributes.ReparsePoint)!=0)continue;
     int width,height;using(var image=Image.FromFile(file)){width=image.Width;height=image.Height;if((long)width*height>20000000)continue;}
     p.Add(new Picture{Path=file,Size=fi.Length,Sha=Fingerprint.Exact(file),Hash=Fingerprint.Visual(file),Width=width,Height=height});
    }catch(IOException){}catch(ArgumentException){}catch(UnauthorizedAccessException){}}
    foreach(string sub in Directory.EnumerateDirectories(d))if(todo.Count<4000)todo.Push(sub);
   }catch(IOException){}catch(UnauthorizedAccessException){}
  }
  return p;
 }
 static int Find(int[] parent,int x){while(parent[x]!=x){parent[x]=parent[parent[x]];x=parent[x];}return x;}
 public static List<Group> Groups(List<Picture> pictures,int threshold){int n=pictures.Count;var parent=new int[n];for(int i=0;i<n;i++)parent[i]=i;
  for(int i=0;i<n;i++)for(int j=i+1;j<n;j++)if(pictures[i].Sha==pictures[j].Sha||(threshold>=0&&Fingerprint.Distance(pictures[i].Hash,pictures[j].Hash)<=threshold)){int a=Find(parent,i),b=Find(parent,j);if(a!=b)parent[b]=a;}
  var g=new Dictionary<int,Group>();for(int i=0;i<n;i++){int k=Find(parent,i);if(!g.ContainsKey(k))g[k]=new Group();g[k].Items.Add(pictures[i]);}
  var result=new List<Group>();foreach(var x in g.Values){if(x.Items.Count<2)continue;x.Exact=x.Items.All(a=>a.Sha==x.Items[0].Sha);x.Keeper=x.Items.OrderByDescending(a=>(long)a.Width*a.Height).ThenByDescending(a=>a.Size).First();result.Add(x);}return result;
 }
}
