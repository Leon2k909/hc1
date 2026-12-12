namespace Facepunch;

/// <summary>Optional Overclock skins. The same choice follows the player across HC1's two team items.</summary>
internal sealed class KnifeAppearance
{
	const string Folder = "materials/scifi/knives/";
	public const string Flutter = Folder + "butterfly.vmdl";
	public const string Hookline = Folder + "karambit.vmdl";
	public const string Aurora = Folder + "finishes/aurora.vmdl";
	public const string Ruby = Folder + "finishes/ruby.vmdl";
	public const string BlackPearl = Folder + "finishes/pearl.vmdl";
	public const string Graphite = Folder + "graphite/graphite.vmdl";

	readonly Model[] _models;
	readonly KnifeInspectHand _hand = new();
	readonly bool _butterfly;
	readonly bool _smoothInspect;
	GameObject[] _pieces;
	bool _atRest;

	public float Duration => _butterfly ? KnifeInspect.FlutterDuration : KnifeInspect.HooklineDuration;

	KnifeAppearance( bool butterfly, Model[] models )
	{
		_butterfly = butterfly;
		_smoothInspect = models[0].Name is Aurora or Ruby or BlackPearl or Graphite;
		_models = models;
	}

	public static KnifeAppearance Create( SkinnedModelRenderer rig, Model model )
	{
		if ( !rig.IsValid() || rig.Model?.Name != "models/weapons/sbox_melee_trenchknife/v_trenchknife.vmdl" )
			return null;

		var butterfly = model.Name == Flutter;
		var models = butterfly
			? new[] { Model.Load( Folder + "butterfly_blade.vmdl" ), Model.Load( Folder + "butterfly_handle_safe.vmdl" ), Model.Load( Folder + "butterfly_handle_bite.vmdl" ) }
			: new[] { model };
		if ( models.Any( m => m is null || m.IsError ) ) return null;
		rig.CreateBoneObjects = true;
		return new KnifeAppearance( butterfly, models );
	}

	// The viewmodel may not have its bones yet when the prefab is first cloned.
	bool Attach( SkinnedModelRenderer rig )
	{
		var bone = rig.GetBoneObject( "weapon_root" );
		if ( !bone.IsValid() ) return false;

		_pieces = new GameObject[_models.Length];
		for ( int i = 0; i < _models.Length; i++ )
		{
			var obj = new GameObject( bone, true, _butterfly ? "Flutter" : "Hookline" );
			obj.Flags |= GameObjectFlags.NotSaved | GameObjectFlags.NotNetworked;
			obj.Tags.Add( "viewmodel" );
			var part = obj.AddComponent<ModelRenderer>();
			part.Model = _models[i];
			part.RenderType = ModelRenderer.ShadowRenderType.Off;
			part.RenderOptions.Game = false;
			part.RenderOptions.Overlay = true;
			_pieces[i] = obj;
		}

		rig.BodyGroups = 0;
		return true;
	}

	public void Release() => _hand.Release();

	// The stock viewmodel hangs below the frame on wide displays. Move only the cosmetic rig.
	// Keep the hand on the right at rest, then give the full spin room as it crosses the screen.
	private Vector3 Framing( WeaponInspectAnimation inspect )
	{
		var rest = _butterfly ? new Vector3( 1.6f, -2.35f, 2.7f ) : new Vector3( 2.75f, -1.95f, 2.5f );
		if ( !inspect.IsActive ) return rest;
		var seconds = inspect.Elapsed;
		var phase = Math.Clamp( MathF.Min( seconds, Duration - seconds ) / .44f, 0f, 1f );
		var blend = phase * phase * (3f - 2f * phase) * inspect.Weight;
		if ( _butterfly ) return Vector3.Lerp( rest, new Vector3( 2f, -0.7f, 0.6f ), blend );

		var fromSpin = MathF.Min( MathF.Abs( seconds - 1.13f ), MathF.Abs( seconds - 2.7f ) );
		var sweep = Math.Clamp( (0.69f - fromSpin) / .45f, 0f, 1f );
		sweep = sweep * sweep * (3f - 2f * sweep);
		var wide = Math.Clamp( Screen.Width / MathF.Max( Screen.Height, 1f ) - 1.78f, 0f, 1.3f );
		var display = new Vector3( 4.3f + (4.65f + 7.5f * wide) * sweep, -2.15f, 2.1f + 1.35f * sweep );
		return Vector3.Lerp( rest, display, blend );
	}

	// Tilt the whole Hookline rig about the index joint so the silhouette clears the sleeve.
	static readonly Vector3 HookPivot = new( 12f, -.42f, -4.9f );
	static readonly Rotation HookTilt = Rotation.From( -26f, -8f, -19f );
	static readonly Transform HookPose = new( HookPivot - HookTilt * HookPivot, HookTilt );

	private Transform Frame( Vector3 offset, Transform pose )
	{
		if ( !_butterfly ) pose = pose.ToWorld( HookPose );
		return new Transform( pose.Position + offset, pose.Rotation );
	}

	public Transform Pose( SkinnedModelRenderer rig, WeaponInspectAnimation inspect, float scale, float turn )
	{
		if ( !rig.IsValid() ) return inspect.Pose;
		// The bone objects can be recreated with the rig. Bind again before updating their children.
		if ( _pieces is null || !_pieces[0].IsValid() )
		{
			Release();
			if ( !Attach( rig ) ) return inspect.Pose;
			_atRest = false;
		}
		var framing = Framing( inspect );
		if ( !inspect.IsActive && _atRest ) return Frame( framing, new Transform( Vector3.Zero, Rotation.Identity ) );
		_atRest = !inspect.IsActive;

		var seconds = inspect.Elapsed;
		var t = seconds / Duration;
		var weight = inspect.Weight;
		var open = 0f;
		if ( _butterfly )
		{
			KnifeInspect.Flutter( t, weight, out var blade, out var fixedPart, out var movingPart );
			_pieces[0].LocalTransform = blade;
			_pieces[1].LocalTransform = fixedPart;
			_pieces[2].LocalTransform = movingPart;
		}
		else
		{
			_pieces[0].LocalTransform = KnifeInspect.Hookline( seconds, weight, out open );
		}

		if ( _atRest )
		{
			Release();
			return Frame( framing, new Transform( Vector3.Zero, Rotation.Identity ) );
		}

		_hand.Pose( rig, _butterfly, t, open, weight );
		var pose = KnifeInspect.RigPose( _butterfly, seconds, weight, scale, turn, _smoothInspect );
		return Frame( framing, pose );
	}
}
