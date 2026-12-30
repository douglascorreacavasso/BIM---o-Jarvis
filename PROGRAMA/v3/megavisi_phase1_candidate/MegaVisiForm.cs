using System;using System.IO;using System.Drawing;using System.Windows.Forms;using System.Collections.Generic;using System.Linq;
public sealed class MegaVisiForm:Form{
 TextBox root=new TextBox(),exclude=new TextBox(),detail=new TextBox();ComboBox filter=new ComboBox();ListBox groups=new ListBox(),items=new ListBox();PictureBox preview=new PictureBox();Label status=new Label();Button scan=new Button(),keeper=new Button(),save=new Button();
 public List<Group> Results=new List<Group>();
 Button Btn(string label,int x,int y,EventHandler click){var b=new Button{Text=label,Left=x,Top=y,Width=110,Height=30};b.Click+=click;Controls.Add(b);return b;}
 public MegaVisiForm(){Text="MegaVisi - Fase 1";Width=1000;Height=680;BackColor=Color.FromArgb(18,30,47);ForeColor=Color.White;Font=new Font("Segoe UI",10);
 root.SetBounds(12,12,630,30);Controls.Add(root);Btn("Pasta",654,12,(s,e)=>Choose(root));
 exclude.SetBounds(12,50,630,30);Controls.Add(exclude);Btn("Excluir pasta",654,50,(s,e)=>Choose(exclude));
 filter.SetBounds(12,90,190,30);filter.DropDownStyle=ComboBoxStyle.DropDownList;filter.Items.AddRange(new object[]{"Somente exatos","Estrito (4)","Normal (8)","Flexivel (12)"});filter.SelectedIndex=2;Controls.Add(filter);
 scan=Btn("Analisar",215,88,(s,e)=>{try{LoadResults(root.Text,exclude.Text,Threshold());}catch(Exception ex){status.Text=ex.Message;}});
 keeper=Btn("Manter",330,88,(s,e)=>MarkKeeper());save=Btn("Exportar",445,88,(s,e)=>Export());
 groups.SetBounds(12,130,200,440);items.SetBounds(222,130,360,440);Controls.Add(groups);Controls.Add(items);
 preview.SetBounds(592,130,380,260);preview.SizeMode=PictureBoxSizeMode.Zoom;preview.BackColor=Color.Black;Controls.Add(preview);
 detail.SetBounds(592,400,380,170);detail.Multiline=true;detail.ReadOnly=true;Controls.Add(detail);status.SetBounds(12,580,950,40);Controls.Add(status);
 groups.SelectedIndexChanged+=(s,e)=>ShowGroup();items.SelectedIndexChanged+=(s,e)=>ShowItem();status.Text="Selecione uma pasta. Somente leitura; limite de 500 imagens.";
 }
 void Choose(TextBox box){using(var dlg=new FolderBrowserDialog())if(dlg.ShowDialog()==DialogResult.OK)box.Text=dlg.SelectedPath;}
 int Threshold(){return new[]{-1,4,8,12}[filter.SelectedIndex];}
 public void LoadResults(string folder,string excluded,int threshold){if(!Directory.Exists(folder))throw new ArgumentException("Pasta invalida");var pic=Engine.Scan(folder,excluded);Results=Engine.Groups(pic,threshold);groups.Items.Clear();items.Items.Clear();foreach(var g in Results)groups.Items.Add(g);status.Text=pic.Count+" imagens avaliadas; "+Results.Count+" grupos. Nenhum arquivo alterado."+(pic.Count>=Engine.MaxImages?" Limite da fase 1 atingido.":"");if(groups.Items.Count>0)groups.SelectedIndex=0;}
 void ShowGroup(){items.Items.Clear();var g=groups.SelectedItem as Group;if(g==null)return;foreach(var x in g.Items)items.Items.Add(x);if(items.Items.Count>0)items.SelectedIndex=0;}
 void ShowItem(){var x=items.SelectedItem as Picture;var g=groups.SelectedItem as Group;if(x==null||g==null)return;try{using(var source=Image.FromFile(x.Path)){var copy=new Bitmap(source);if(preview.Image!=null)preview.Image.Dispose();preview.Image=copy;}detail.Text=x.Path+Environment.NewLine+x.Width+" x "+x.Height+Environment.NewLine+x.Size+" bytes"+Environment.NewLine+(g.Keeper==x?"MANTER":"CANDIDATO")+(g.Exact?" | Igualdade exata":" | Grupo perceptual");}catch(Exception ex){status.Text=ex.Message;}}
 public void MarkKeeper(){var x=items.SelectedItem as Picture;var g=groups.SelectedItem as Group;if(x!=null&&g!=null){g.Keeper=x;ShowItem();}}
 static string Csv(string s){string q=((char)34).ToString();return q+s.Replace(q,q+q)+q;}
 public void WriteReport(string path){using(var f=new StreamWriter(path)){f.WriteLine("group,kind,path,keeper,bytes");for(int i=0;i<Results.Count;i++)foreach(var x in Results[i].Items)f.WriteLine(i+","+(Results[i].Exact?"exact":"similar")+","+Csv(x.Path)+","+(Results[i].Keeper==x?"yes":"no")+","+x.Size);}}
 void Export(){using(var d=new SaveFileDialog{Filter="CSV|*.csv",FileName="MegaVisi-resultados.csv"})if(d.ShowDialog()==DialogResult.OK){WriteReport(d.FileName);status.Text="Relatorio em CSV. Nenhuma exclusao.";}}
 protected override void Dispose(bool disposing){if(disposing&&preview.Image!=null)preview.Image.Dispose();base.Dispose(disposing);}
}
public static class Program{
 [STAThread] public static int Main(string[] args){Application.EnableVisualStyles();
  if(args.Length==2&&args[0]=="--self-test"){
   string fixture=args[1],excluded=Path.Combine(fixture,"excluded"),proof=Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"selftest-result.txt");
   var passes=new List<string>();Action<bool,string> check=(v,n)=>{if(!v)throw new Exception(n);passes.Add(n);};
   try{
    using(var f=new MegaVisiForm()){
     f.LoadResults(fixture,excluded,-1);check(f.Results.Count==1&&f.Results[0].Items.Count==2&&f.Results[0].Exact,"exact mode");
     f.LoadResults(fixture,excluded,8);check(f.Results.Count==1&&f.Results[0].Items.Count==3&&!f.Results[0].Exact,"similar mode");
     check(f.Results[0].Keeper.Width==144,"keeper resolution");
     check(f.Results[0].Items.All(x=>!x.Path.Contains("excluded")),"folder exclusion");
     check(f.Controls.Count>=10,"real form controls");
     f.MarkKeeper();check(f.Results[0].Keeper!=null,"keeper selection");
     string csv=Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"fixture-report.csv");f.WriteReport(csv);check(File.ReadAllLines(csv).Length==4,"CSV rows");
     check(Directory.GetFiles(fixture,"*.png").Length==4,"source fixtures preserved");
    }
    File.WriteAllLines(proof,passes);return 0;
   }catch(Exception e){File.WriteAllText(proof,"FAILED "+e.Message);return 1;}
  }
  Application.Run(new MegaVisiForm());return 0;
 }
}
