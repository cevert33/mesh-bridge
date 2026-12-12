# SPDX-FileCopyrightText: 2026 Martin Plumas
# SPDX-License-Identifier: GPL-3.0-or-later

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies @([Drawing.Graphics].Assembly.Location,[Drawing.Color].Assembly.Location,'System.Runtime.dll','System.Drawing.dll','System.Collections.dll','System.Private.Windows.Core.dll','System.Private.Windows.GdiPlus.dll') -TypeDefinition @"
using System;
using System.IO;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
public static class ShelfArt0 {
 static Graphics g;
 static Color c(string v){ return ColorTranslator.FromHtml(v); }
 static PointF[] pts(float[] p){var a=new PointF[p.Length/2];for(int i=0;i<a.Length;i++)a[i]=new PointF(p[i*2],p[i*2+1]);return a;}
 static void line(string col,params float[] p){using(var pen=new Pen(c(col),1.6f)){pen.LineJoin=LineJoin.Round;g.DrawLines(pen,pts(p));}}
 static void face(string fill,string edge,params float[] p){using(var b=new SolidBrush(c(fill)))g.FillPolygon(b,pts(p));using(var pen=new Pen(c(edge),1.3f))g.DrawPolygon(pen,pts(p));}
 static void oval(string fill,string edge,float x,float y,float w,float h){var r=new RectangleF(x,y,w,h);if(fill!=null)using(var b=new SolidBrush(c(fill)))g.FillEllipse(b,r);using(var p=new Pen(c(edge),1.4f))g.DrawEllipse(p,r);}
 const string ink="#b4e4e6", top="#4ca3b1", left="#326e80", right="#214c61", gold="#ffb951";
 static void box(){face(left,ink,6,14,24,21,24,42,6,33);face(right,ink,24,21,42,13,42,33,24,42);face(top,ink,6,14,24,5,42,13,24,21);}
 static void tile(){face(left,ink,4,27,27,13,44,22,22,38);}
 public static void Build(string dir){Directory.CreateDirectory(dir);foreach(var name in new[]{"cube","sphere","cylinder","cone","plane","torus","extrude","bevel","loop","cut","bridge","merge","quad","move","rotate","scale","select","four","vertex","edge","face","uv","key","curve","snap","frame"}){
 using(var bmp=new Bitmap(96,96)){using(g=Graphics.FromImage(bmp)){g.SmoothingMode=SmoothingMode.AntiAlias;g.ScaleTransform(2,2);
 switch(name){
 case "cube":box();break;
 case "sphere":oval(left,ink,5,5,38,38);oval(null,ink,14,5,20,38);oval(null,ink,5,16,38,15);break;
 case "cylinder":face(left,ink,9,10,39,10,39,35,33,40,17,40,9,35);oval(top,ink,9,5,30,12);line(ink,15,16,15,37);line(ink,32,16,32,37);break;
 case "cone":face(left,ink,24,4,43,35,38,40,24,43,10,40,5,35);line(ink,24,4,16,40);line(ink,24,4,32,40);break;
 case "torus":oval(left,ink,3,11,42,27);oval("#303538",ink,14,17,20,10);line(ink,7,18,14,21);line(ink,35,25,40,30);break;
 case "plane":tile();line(ink,13,22,31,32);line(ink,13,32,36,17);break;
 case "extrude":tile();face("#a27940",gold,15,24,15,14,24,9,33,14,33,24,24,29);line(gold,15,14,24,19,33,14);line(gold,24,19,24,29);break;
 case "bevel":box();face("#b67b34",gold,7,12,23,5,28,8,11,17);break;
 case "loop":box();line(gold,15,9,33,17,33,38);line(gold,15,9,15,36);break;
 case "cut":tile();line(gold,9,33,33,17,41,5);oval(gold,gold,7,31,4,4);oval(gold,gold,31,15,4,4);break;
 case "bridge":face(left,ink,2,24,9,20,15,23,15,36,9,39,2,36);face(left,ink,31,12,38,8,45,11,45,24,38,27,31,24);face("#946c38",gold,15,23,31,12,31,24,15,36);break;
 case "merge":tile();line(gold,5,9,20,23,15,23);line(gold,39,7,28,20,28,14);oval(gold,gold,21,21,6,6);break;
 case "quad":tile();line(gold,6,27,27,14,42,22,22,36,6,27);break;
 case "select":face("#dbdce0","#f2f2f2",9,4,37,24,24,25,29,39,22,42,17,28,10,36);break;
 case "move":line("#ef6b69",23,27,43,30,38,25);line("#75d887",23,27,23,4,18,11);line("#70aeff",23,27,7,39,15,37);break;
 case "rotate":oval(null,"#ef6b69",9,7,29,34);oval(null,"#75d887",6,17,36,16);line("#70aeff",9,37,37,9);break;
 case "scale":foreach(var p in new[]{new[]{23,26,23,8},new[]{23,26,39,32},new[]{23,26,9,38}})line(ink,p[0],p[1],p[2],p[3]);face("#72d095",ink,19,4,27,4,27,12,19,12);face("#e37568",ink,36,28,44,28,44,36,36,36);face("#6e9ad5",ink,4,35,12,35,12,43,4,43);break;
 case "four":for(int i=0;i<4;i++){int x=4+(i%2)*21,y=6+(i/2)*19;face(right,ink,x,y,x+17,y,x+17,y+15,x,y+15);}break;
 case "vertex":box();oval(gold,gold,20,17,8,8);break;
 case "edge":box();line(gold,24,21,42,13);break;
 case "face":box();face("#a17639",gold,24,21,42,13,42,33,24,42);break;
 case "uv":face(left,ink,5,6,42,6,42,42,5,42);line(gold,7,30,19,15,37,11,31,34,7,30);break;
 case "key":oval(gold,gold,5,8,17,17);line(gold,18,21,37,39,42,34,37,29);break;
 case "curve":line(ink,4,37,11,21,18,13,26,15,32,24,38,24,44,12);break;
 case "snap":line(gold,6,12,6,31,14,39,29,39,38,31,38,12);break;
 case "frame":line(ink,4,17,4,5,17,5);line(ink,30,5,43,5,43,17);line(ink,43,30,43,43,30,43);line(ink,17,43,4,43,4,30);break;
 } }bmp.Save(Path.Combine(dir,name+".png"),ImageFormat.Png);}}}
}
"@
[ShelfArt0]::Build((Join-Path $PSScriptRoot '../maya_icons'))
