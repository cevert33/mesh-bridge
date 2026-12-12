# SPDX-FileCopyrightText: 2026 Martin Plumas
# SPDX-License-Identifier: GPL-3.0-or-later

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies @([Drawing.Graphics].Assembly.Location,[Drawing.Color].Assembly.Location,'System.Runtime.dll','System.Drawing.dll','System.Collections.dll','System.Private.Windows.Core.dll','System.Private.Windows.GdiPlus.dll') -TypeDefinition @"
using System;
using System.IO;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
public static class ShelfArt1 {
 static Graphics g;
 static Color c(string v){ return ColorTranslator.FromHtml(v); }
 static PointF[] pts(float[] p){var a=new PointF[p.Length/2];for(int i=0;i<a.Length;i++)a[i]=new PointF(p[i*2],p[i*2+1]);return a;}
 static void line(string col,params float[] p){using(var pen=new Pen(c(col),1.6f)){pen.LineJoin=LineJoin.Round;g.DrawLines(pen,pts(p));}}
 static void face(string fill,string edge,params float[] p){using(var b=new SolidBrush(c(fill)))g.FillPolygon(b,pts(p));using(var pen=new Pen(c(edge),1.3f))g.DrawPolygon(pen,pts(p));}
 static void oval(string fill,string edge,float x,float y,float w,float h){var r=new RectangleF(x,y,w,h);if(fill!=null)using(var b=new SolidBrush(c(fill)))g.FillEllipse(b,r);using(var p=new Pen(c(edge),1.4f))g.DrawEllipse(p,r);}
 const string ink="#b4e4e6", top="#4ca3b1", left="#326e80", right="#214c61", gold="#ffb951";
 static void box(){face(left,ink,6,14,24,21,24,42,6,33);face(right,ink,24,21,42,13,42,33,24,42);face(top,ink,6,14,24,5,42,13,24,21);}
 static void tile(){face(left,ink,4,27,27,13,44,22,22,38);}
 public static void Build(string dir){Directory.CreateDirectory(dir);foreach(var name in new[]{"inset","build","mirror","combine","separate","center","freeze","circle","seam","sew","smart","uvscale","pack","uveditor","tri","weld","holes","bad","hard","soft","flip","recalc"}){
 using(var bmp=new Bitmap(96,96)){using(g=Graphics.FromImage(bmp)){g.SmoothingMode=SmoothingMode.AntiAlias;g.ScaleTransform(2,2);
 switch(name){
 case "inset":tile();face("#a17639",gold,14,26,27,19,35,22,22,31);break;
 case "build":face(left,ink,6,9,23,9,23,24,6,24);face(right,ink,6,24,23,24,23,40,6,40);face(top,ink,23,24,40,24,40,40,23,40);line(gold,23,10,39,7,40,24);oval(gold,gold,36,4,5,5);break;
 case "mirror":face(left,ink,4,11,18,17,18,39,4,33);face(top,ink,44,11,30,17,30,39,44,33);line(gold,24,3,24,45);break;
 case "combine":face(left,ink,4,10,24,10,24,30,4,30);face(top,ink,20,19,42,19,42,40,20,40);line(gold,14,19,14,40,20,40);break;
 case "separate":face(left,ink,3,6,20,6,20,23,3,23);face(top,ink,27,25,44,25,44,42,27,42);line(gold,11,37,11,27,7,31);line(gold,37,9,37,19,33,15);break;
 case "center":box();oval(null,gold,16,15,16,16);line(gold,24,11,24,35);line(gold,12,23,36,23);break;
 case "freeze":for(int i=0;i<6;i++){g.TranslateTransform(24,24);g.RotateTransform(i*60);line(ink,0,0,0,-20);line(ink,-5,-16,0,-11,5,-16);g.ResetTransform();g.ScaleTransform(2,2);}oval(gold,gold,21,21,6,6);break;
 case "circle":oval(null,ink,5,10,38,28);oval(gold,gold,3,22,4,4);oval(gold,gold,40,22,4,4);break;
 case "seam":face(left,ink,4,8,19,8,19,39,4,39);face(right,ink,29,8,44,8,44,39,29,39);line(gold,19,8,19,39);line(gold,29,8,29,39);break;
 case "sew":face(left,ink,6,9,41,9,41,39,6,39);line(gold,24,9,24,39);for(int y=15;y<38;y+=8)line(gold,18,y,30,y);break;
 case "smart":box();line(gold,30,6,42,6,42,16);line(gold,27,21,42,6);break;
 case "uvscale":face(left,ink,6,24,24,24,24,42,6,42);line(gold,13,35,38,10,28,10);line(gold,38,10,38,20);break;
 case "pack":face(right,ink,4,4,44,4,44,44,4,44);face(top,ink,8,8,25,8,25,24,8,24);face(left,ink,29,8,40,8,40,24,29,24);face("#946c38",gold,8,28,40,28,40,40,8,40);break;
 case "uveditor":face(right,ink,3,6,45,6,45,42,3,42);line(ink,4,13,44,13);line(gold,11,28,23,17,37,23,27,37,11,28);break;
 case "tri":tile();line(gold,5,27,43,22);break;
 case "weld":tile();oval(gold,gold,13,19,6,6);oval(gold,gold,27,19,6,6);line(gold,5,13,17,13,13,9);line(gold,41,13,29,13,33,9);break;
 case "holes":tile();face("#946c38",gold,15,26,26,19,34,23,23,31);line(gold,24,4,24,16,19,11);break;
 case "bad":face(left,ink,4,6,21,6,21,24,4,24);face(right,ink,21,24,43,24,43,42,21,42);oval(gold,gold,17,20,8,8);line(gold,32,5,32,15);oval(gold,gold,31,18,2,2);break;
 case "hard":face(left,ink,5,27,24,11,43,27,43,39,24,24,5,39);line(gold,24,11,24,24);break;
 case "soft":oval(left,ink,4,11,40,28);oval(null,gold,15,11,18,28);break;
 case "flip":tile();line(gold,24,5,24,42,18,36);line(gold,24,5,30,11);break;
 case "recalc":tile();for(int x=13;x<40;x+=11)line(gold,x,28,x,8,x+4,13);break;
 } }bmp.Save(Path.Combine(dir,name+".png"),ImageFormat.Png);}}}
}
"@
[ShelfArt1]::Build((Join-Path $PSScriptRoot '../maya_icons'))
