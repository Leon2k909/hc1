namespace Facepunch;

/// <summary>Overclock's inspect animation curves, in the common first-person rig's local space.</summary>
internal static class KnifeInspect
{
	public const float FlutterDuration = 2.9f;
	public const float HooklineDuration = 3.6f;
	static readonly Vector3 Forearm = new Vector3( 9.45f, 3.35f, 2.65f ).Normal;
	static readonly Vector3 Safe = new( 2f, 0f, 0.21f );
	static readonly Vector3 Bite = new( 2f, 0f, -0.21f );
	static readonly Vector3 Ring = new( -2.95f, 0f, -0.05f );
	static readonly Rotation Seat = Rotation.From( 13f, 0f, 0f ) * Rotation.FromAxis( Vector3.Up, 180f );
	static readonly Vector3 Index = new( 1.3948f, 0f, -0.6829f );

	readonly record struct InspectKey( float T, Vector3 Pos, Vector3 Ang, float Twist = 0f );

	static readonly InspectKey[] FlutterKeys =
	{
		new( 0f, Vector3.Zero, Vector3.Zero ),
		new( 0.14f, new Vector3( 2f, 2.5f, 3f ), new Vector3( -6f, -6f, 0f ) ),
		new( 0.46f, new Vector3( 2.2f, 2.7f, 3.2f ), new Vector3( -7f, -7f, 0f ), -5f ),
		new( 0.6f, new Vector3( 2f, 1.5f, 2.6f ), new Vector3( -10f, -3f, 0f ), -18f ),
		new( 0.88f, new Vector3( 2.2f, 1.6f, 2.8f ), new Vector3( -11f, -4f, 0f ), -22f ),
		new( 1f, Vector3.Zero, Vector3.Zero ),
	};

	static Vector3 ShowPos => new( -0.5f, 3.2f, 2.3f );
	static Vector3 ShowAng => new( -12f, 14f, 4f );

	static readonly InspectKey[] HooklineKeys =
	{
		new( 0f, Vector3.Zero, Vector3.Zero ),
		new( 0.42f, ShowPos + new Vector3( 0.2f, 0.1f, 0.2f ), ShowAng + new Vector3( -2f, 2f, 0f ) ),
		new( 0.8f, ShowPos, ShowAng ),
		new( 1.7f, ShowPos + new Vector3( 0.1f, 0.05f, 0.1f ), ShowAng ),
		// The wrist turns the claw edge-on, the spine to the eye, then back.
		new( 2.0f, ShowPos + new Vector3( 0.4f, -0.6f, 0.4f ), ShowAng + new Vector3( 4f, -48f, -18f ) ),
		new( 2.25f, ShowPos + new Vector3( 0.45f, -0.7f, 0.45f ), ShowAng + new Vector3( 5f, -54f, -20f ) ),
		new( 2.45f, ShowPos, ShowAng ),
		new( 3.2f, ShowPos + new Vector3( 0.1f, 0f, 0.1f ), ShowAng ),
		new( HooklineDuration, Vector3.Zero, Vector3.Zero ),
	};

	// The same weapon_root tracks the stock gestures on both teams. Only change the cosmetic's local pose.
	public static Transform Hookline( float seconds, float weight, out float open )
	{
		var spin = Throw( seconds, 0.95f, 720f, 11.3f, 0.75f ) + Throw( seconds, 2.5f, -720f, 11.3f, 0.75f );
		var rotation = Seat * Rotation.FromAxis( Vector3.Left, Wrap( spin ) * weight );
		open = MathF.Max( Hump( seconds, 0.88f, 1.5f ), Hump( seconds, 2.43f, 3.05f ) );
		return new Transform( Index - rotation * Ring, rotation );
	}

	public static void Flutter( float t, float weight, out Transform blade, out Transform fixedPart, out Transform movingPart )
	{
		float Angle( float lag ) => Wrap( Flip( t, 0.17f, 0.5f, lag ) + Flip( t, 0.6f, 0.9f, lag ) ) * weight;
		var rb = Rotation.FromAxis( Vector3.Left, -Angle( 0f ) );
		blade = new Transform( Safe - rb * Safe, rb );
		fixedPart = new Transform( Safe, Rotation.Identity );
		movingPart = new Transform( Safe + rb * (Bite - Safe), rb * Rotation.FromAxis( Vector3.Left, -Angle( 0.12f ) ) );
	}

	// Continue through intermediate poses, stopping only at reversals. Limiting the tangents keeps
	// the new finishes inside the original animation's range even where the key spacing changes.
	static Vector3 Tangent( InspectKey[] keys, int i, bool angles )
	{
		if ( i <= 0 || i >= keys.Length - 1 ) return Vector3.Zero;
		var a = keys[i - 1];
		var b = keys[i];
		var c = keys[i + 1];
		var left = (angles ? b.Ang - a.Ang : b.Pos - a.Pos) / (b.T - a.T);
		var right = (angles ? c.Ang - b.Ang : c.Pos - b.Pos) / (c.T - b.T);
		static float Slope( float l, float r ) => l * r <= 0f ? 0f : 2f * l * r / (l + r);
		return new Vector3( Slope( left.x, right.x ), Slope( left.y, right.y ), Slope( left.z, right.z ) );
	}

	public static Transform RigPose( bool butterfly, float seconds, float weight, float scale, float rotationScale, bool smooth = false )
	{
		var t = butterfly ? seconds / FlutterDuration : seconds;
		var keys = butterfly ? FlutterKeys : HooklineKeys;
		int i = 0;
		while ( i < keys.Length - 2 && t > keys[i + 1].T ) i++;
		var a = keys[i];
		var b = keys[i + 1];
		var segment = b.T - a.T;
		var phase = Math.Clamp( (t - a.T) / segment, 0f, 1f );
		var u = Ease( phase );
		var pos = Vector3.Lerp( a.Pos, b.Pos, u );
		var ang = Vector3.Lerp( a.Ang, b.Ang, u );
		if ( smooth )
		{
			var left = segment * phase * (1f - phase) * (1f - phase);
			var right = segment * phase * phase * (phase - 1f);
			pos += Tangent( keys, i, false ) * left + Tangent( keys, i + 1, false ) * right;
			ang += Tangent( keys, i, true ) * left + Tangent( keys, i + 1, true ) * right;
		}
		pos *= weight * scale;
		var twist = MathX.Lerp( a.Twist, b.Twist, u );
		if ( butterfly )
			twist += 16f * Open( t );
		else
			ang += new Vector3( Flick( t - 0.95f ) + Flick( t - 2.5f ), 0f, 0f );

		var turn = weight * scale * rotationScale;
		var rot = Rotation.From( ang.x * turn, ang.y * turn, ang.z * turn ) * Rotation.FromAxis( Forearm, twist * turn );
		var pivot = butterfly ? new Vector3( 0.1f, -6.5f, -9.8f ) : new Vector3( 12f, -3.5f, -3.3f );
		return new Transform( pos + pivot - rot * pivot, rot );
	}

	static float Flick( float t ) => -6f * Hump( t, -0.16f, 0.03f ) + 8f * Hump( t, -0.02f, 0.22f ) + 3f * Hump( t, 0.32f, 0.58f );

	static float Wrap( float deg ) => deg - 360f * MathF.Round( deg / 360f );

	public static float Open( float t, float lag = 0f ) =>
		MathF.Max( FlipSwing( t, 0.17f, 0.5f, lag ), FlipSwing( t, 0.6f, 0.9f, lag ) );

	static float FlipSwing( float t, float a, float b, float lag )
	{
		var u = (t - a) / (b - a) - lag;
		if ( u <= 0f || u >= 1f ) return 0f;
		if ( u < 0.42f ) return MathF.Sin( MathF.PI * u / 0.42f );
		if ( u > 0.58f ) return MathF.Sin( MathF.PI * (u - 0.58f) / 0.42f );
		return 0f;
	}

	static float Throw( float t, float at, float degrees, float omega, float zeta )
	{
		const float wind = 22f, windUp = 0.12f;
		var sign = MathF.Sign( degrees );
		if ( t < at - windUp ) return 0f;
		if ( t < at ) return -wind * sign * Ease( (t - (at - windUp)) / windUp );
		var wd = omega * MathF.Sqrt( 1f - zeta * zeta );
		var s = t - at;
		var g = 1f - MathF.Exp( -zeta * omega * s ) * (MathF.Cos( wd * s ) + zeta / MathF.Sqrt( 1f - zeta * zeta ) * MathF.Sin( wd * s ));
		return -wind * sign + (degrees + wind * sign) * g;
	}

	static float Hump( float t, float a, float b )
	{
		var u = (t - a) / (b - a);
		return u <= 0f || u >= 1f ? 0f : MathF.Sin( MathF.PI * u );
	}

	static float Ease( float t )
	{
		t = Math.Clamp( t, 0f, 1f );
		return t * t * (3f - 2f * t);
	}

	static float Flip( float t, float a, float b, float lag )
	{
		var u = Math.Clamp( (t - a) / (b - a) - lag, 0f, 1f );
		if ( u <= 0f || u >= 1f - lag ) return u <= 0f ? 0f : 360f;
		u /= 1f - lag;
		return u < 0.42f ? 180f * Ease( u / 0.42f ) : u < 0.58f ? 180f : 180f + 180f * Ease( (u - 0.58f) / 0.42f );
	}
}

internal sealed class KnifeInspectHand
{
	static readonly Vector3[] SpinOpen = { Vector3.Zero, new( 56f, 36f, 18f ), new( 50f, 32f, 16f ), new( 44f, 28f, 14f ) };
	static readonly string[] Fingers = { "index", "middle", "ring", "pinky" };
	/// <summary> Balisong opening (degrees, base to tip joint) per finger: the outer fingers let go more. </summary>
	static readonly Vector3[] FlipOpen =
	{
		new( 38f, 26f, 12f ),
		new( 50f, 32f, 16f ),
		new( 58f, 36f, 18f ),
		new( 64f, 40f, 20f ),
	};
	SkinnedModelRenderer _gun;
	GameObject[] _bones;
	Rotation[] _base;

	public void Pose( SkinnedModelRenderer gun, bool butterfly, float t, float spinOpen, float weight )
	{
		if ( _gun != gun && !Capture( gun ) ) return;
		for ( int f = 0; f < Fingers.Length; f++ )
		{
			var deg = butterfly ? FlipOpen[f] * KnifeInspect.Open( t, f * 0.045f ) : SpinOpen[f] * spinOpen;
			for ( int j = 0; j < 3; j++ )
				Set( f * 3 + j, Rotation.FromAxis( Vector3.Left, -deg[j] * weight ) );
		}
		var push = (butterfly ? KnifeInspect.Open( t, -0.03f ) : spinOpen) * weight;
		Set( 12, Rotation.FromAxis( Vector3.Up, 24f * push ) );
		Set( 13, Rotation.FromAxis( Vector3.Left, -18f * push ) );
		Set( 14, Rotation.FromAxis( Vector3.Left, -12f * push ) );
	}

	/// <summary> Hands the bones back to the animation. </summary>
	public void Release()
	{
		if ( _bones is not null )
			foreach ( var b in _bones )
				if ( b.IsValid() ) b.Flags &= ~GameObjectFlags.ProceduralBone;
		_gun = null;
		_bones = null;
		_base = null;
	}

	/// <summary> Takes the bones over from the animation, keeping their current (clenched) pose as the rest pose. </summary>
	bool Capture( SkinnedModelRenderer gun )
	{
		Release();
		var bones = new GameObject[15];
		for ( int f = 0; f < Fingers.Length; f++ )
			for ( int j = 0; j < 3; j++ )
				bones[f * 3 + j] = gun.GetBoneObject( $"finger_{Fingers[f]}_{j}_R" );
		for ( int j = 0; j < 3; j++ )
			bones[12 + j] = gun.GetBoneObject( $"finger_thumb_{j}_R" );
		if ( bones.Any( b => !b.IsValid() || (b.Flags & GameObjectFlags.ProceduralBone) != 0 ) ) return false;

		_gun = gun;
		_bones = bones;
		_base = bones.Select( b => b.LocalRotation ).ToArray();
		foreach ( var b in bones ) b.Flags |= GameObjectFlags.ProceduralBone;
		return true;
	}

	void Set( int i, Rotation offset )
	{
		if ( _bones[i].IsValid() ) _bones[i].LocalRotation = _base[i] * offset;
	}
}
