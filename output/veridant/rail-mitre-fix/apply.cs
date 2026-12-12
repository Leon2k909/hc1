
var root = Sandbox.Project.Current.GetRootPath();
var source = System.IO.Path.Combine(root, "output/veridant/rail-mitre-fix/part_1-mitred.obj");
var target = System.IO.Path.Combine(root, "Assets/models/maps/veridant/garden-without-pavilion/part_1.obj");
System.IO.File.Copy(source, target, true);
Editor.AssetSystem.RegisterFile(target);
return "Mitred rail vertices installed";
