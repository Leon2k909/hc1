namespace Facepunch;

public sealed partial class ViewModelClothing
{
	const string GlovesMaterial = "materials/operators/first_person/v2/gloves.vmat";
	static readonly string[] SurfaceTextures = { "g_tColor", "g_tNormal", "g_tRma", "g_tFineNormal", "g_tFineData" };
	Material _shirt, _gloves;

	void RequestDetailedTextureMips()
	{
		RequestMips( _shirt );
		RequestMips( _gloves );
	}

	static void RequestMips( Material material )
	{
		if ( material is null || material.IsError ) return;
		foreach ( var key in SurfaceTextures )
		{
			var texture = material.GetTexture( key );
			if ( texture is null || !texture.IsValid || texture.IsError ) continue;
			texture.MarkUsed( Math.Max( texture.Width, texture.Height ) );
		}
	}

	void ApplyDetailedMaterials( SkinnedModelRenderer renderer )
	{
		if ( !renderer.IsValid() || renderer.Model is null ) return;
		for ( int i = 0; i < renderer.Model.Materials.Length; i++ )
		{
			var original = renderer.Model.Materials[i];
			if ( original is null || original.IsError ) continue;
			var path = original.Name;
			if ( path.Contains( "/army_shirt/", StringComparison.OrdinalIgnoreCase ) )
			{
				// Use the character's own print, normals and dye. Remove only the old
				// sleeve override on outfits that survived a hotload.
				if ( renderer.Materials.GetOverride( i )?.Name == "materials/operators/first_person/v4/shirt.vmat" )
					renderer.Materials.SetOverride( i, null );
				_shirt = renderer.Materials.GetOverride( i ) ?? original;
				continue;
			}
			if ( !path.Contains( "/fingerless_gloves/", StringComparison.OrdinalIgnoreCase ) ) continue;
			if ( _gloves is null || _gloves.IsError ) _gloves = Material.Load( GlovesMaterial );
			if ( _gloves is null || _gloves.IsError ) continue;
			if ( renderer.Materials.GetOverride( i ) != _gloves ) renderer.Materials.SetOverride( i, _gloves );
		}
	}
}
