namespace Facepunch;

/// <summary>Local irrigation visuals, shown in the editor and during play.</summary>
public sealed class LawnSprinklerFlow : Component, Component.ExecuteInEditor, Component.DontExecuteOnServer
{
	[Property] public bool Running { get; set; } = true;
	[Property] public float ThrowDistance { get; set; } = 96f;
	[Property] public float ArcDegrees { get; set; } = 70f;
	[Property] public float SweepSeconds { get; set; } = 9f;
	[Property] public float Phase { get; set; }

	private const int Jets = 5;
	private const int DropsPerJet = 64;
	private SceneObject _rotor;
	private SceneObject _jets;
	private ParticleEffect _spray;
	private LawnSprinklerDrops _controller;
	private float _builtRange;

	protected override void OnUpdate()
	{
		_rotor ??= new SceneObject( Scene.SceneWorld,
			Model.Load( "models/props/veridant/lawn_sprinkler_v1/rotor.vmdl" ), WorldTransform );
		if ( !Running )
		{
			ReleaseWater();
			return;
		}

		var frame = new LawnSprinklerDrops.SprayFrame( WorldTransform, Time.Now,
			Math.Clamp( ThrowDistance, 48f, 180f ), Math.Clamp( ArcDegrees, 0f, 140f ),
			MathF.Max( SweepSeconds, .5f ), Phase );
		var transform = new Transform( WorldPosition,
			WorldRotation * Rotation.FromYaw( LawnSprinklerDrops.Heading( frame, frame.Time ) ), WorldScale );
		_rotor.Transform = transform;
		_rotor.Flags.CastShadows = true;
		if ( _jets is null || MathF.Abs( frame.Range - _builtRange ) > .01f )
			BuildJets( frame );
		_jets.Transform = transform;

		if ( !_spray.IsValid() )
		{
			_spray = FireParticles.Create<LawnSprinklerDrops>( GameObject, "Irrigation droplets",
				FireParticles.Spark, Jets * DropsPerJet, additive: false, feather: 0f );
			_spray.Lifetime = 100000f;
			_spray.GetComponent<ParticleSpriteRenderer>().FaceVelocity = true;
			_controller = _spray.GetComponent<LawnSprinklerDrops>();
		}
		_controller.Frame = frame;
		for ( var index = _spray.ParticleCount; index < Jets * DropsPerJet; index++ )
		{
			var seed = index * .618034f;
			var particle = _spray.Emit( WorldPosition, seed - MathF.Floor( seed ) );
			particle.StartPosition = new Vector3( index / DropsPerJet, index % DropsPerJet, seed );
			particle.Alpha = 0f;
			particle.Size = .1f;
		}
	}

	private void BuildJets( LawnSprinklerDrops.SprayFrame frame )
	{
		_jets?.Delete();
		const int steps = 12;
		const int sides = 6;
		var vertices = new List<Vertex>();
		var indices = new List<int>();
		var fixedFrame = frame with { Time = 0f, Arc = 0f, Phase = 0f };
		for ( var jet = 0; jet < Jets; jet++ )
		{
			var start = vertices.Count;
			for ( var step = 0; step <= steps; step++ )
			{
				var fraction = step / (float)steps * .25f;
				var point = LawnSprinklerDrops.Point( fixedFrame, jet, fraction, 0f, out var velocity );
				var tangent = velocity.Normal;
				var across = Vector3.Cross( Vector3.Up, tangent ).Normal;
				var up = Vector3.Cross( tangent, across );
				for ( var side = 0; side <= sides; side++ )
				{
					var angle = side * MathF.Tau / sides;
					var normal = across * MathF.Cos( angle ) + up * MathF.Sin( angle );
					var radius = .07f - .045f * step / steps;
					vertices.Add( new Vertex( point + normal * radius, normal, tangent,
						new Vector4( side / (float)sides, fraction, 0, 0 ) ) );
					if ( step < steps && side < sides )
					{
						var a = start + step * (sides + 1) + side;
						var b = a + sides + 1;
						indices.AddRange( [a, a + 1, b, a + 1, b + 1, b] );
					}
				}
			}
		}
		var mesh = new Mesh( Material.Load( "materials/veridant/fountain_droplet.vmat" ) );
		mesh.CreateVertexBuffer( vertices.Count, vertices.ToArray() );
		mesh.CreateIndexBuffer( indices.Count, indices.ToArray() );
		mesh.Bounds = BBox.FromPoints( vertices.Select( vertex => vertex.Position ) );
		_jets = new SceneObject( Scene.SceneWorld, Model.Builder.AddMesh( mesh ).Create(), WorldTransform );
		_jets.Flags.CastShadows = false;
		_builtRange = frame.Range;
	}

	private void ReleaseWater()
	{
		_jets?.Delete();
		_jets = null;
		if ( _spray.IsValid() ) _spray.GameObject.Destroy();
		_spray = null;
		_controller = null;
	}

	protected override void OnDisabled()
	{
		ReleaseWater();
		_rotor?.Delete();
		_rotor = null;
	}

	protected override void OnDestroy() => OnDisabled();
}

/// <summary>Recycled ballistic droplets, using the game's existing particle renderer.</summary>
[Hide]
public sealed class LawnSprinklerDrops : ParticleController, Component.ExecuteInEditor
{
	public sealed record SprayFrame( Transform World, float Time, float Range, float Arc, float Sweep, float Phase );
	public SprayFrame Frame { get; set; }
	private SprayFrame _frame;
	private const float Gravity = 386f;
	private static readonly Vector3 Outlet = new( 1.076f, 0, 3.733f );

	protected override void OnBeforeStep( float delta ) => _frame = Frame;

	internal static float Heading( SprayFrame frame, float time ) =>
		MathF.Sin( (time + frame.Phase) * MathF.Tau / frame.Sweep ) * frame.Arc * .5f;

	internal static float FlightTime( SprayFrame frame, int jet )
	{
		var range = frame.Range * (.84f + .04f * jet);
		var elevation = (23f + 2f * jet) * MathF.PI / 180f;
		var speed = MathF.Sqrt( Gravity * range * range / (2f * (Outlet.z + range * MathF.Tan( elevation ))) );
		return range / speed;
	}

	internal static Vector3 Point( SprayFrame frame, int jet, float fraction, float lane, out Vector3 velocity )
	{
		var range = frame.Range * (.84f + .04f * jet);
		var flight = FlightTime( frame, jet );
		var age = flight * fraction;
		var speed = range / flight;
		var heading = Heading( frame, frame.Time - age ) * MathF.PI / 180f;
		var angle = heading + ((jet - 2) * 3f + lane) * MathF.PI / 180f;
		var direction = new Vector3( MathF.Cos( angle ), MathF.Sin( angle ), 0 );
		var origin = new Vector3( Outlet.x * MathF.Cos( heading ), Outlet.x * MathF.Sin( heading ), Outlet.z );
		var upward = speed * MathF.Tan( (23f + 2f * jet) * MathF.PI / 180f );
		velocity = direction * speed + Vector3.Up * (upward - Gravity * age);
		return origin + direction * (speed * age) + Vector3.Up * (upward * age - .5f * Gravity * age * age);
	}

	protected override void OnParticleStep( Particle particle, float lifeDelta )
	{
		var frame = _frame;
		if ( frame is null )
		{
			particle.Alpha = 0f;
			return;
		}
		var jet = (int)particle.StartPosition.x;
		var drop = particle.StartPosition.y;
		var seed = particle.StartPosition.z;
		var clock = frame.Time / FlightTime( frame, jet ) + seed;
		var fraction = clock - MathF.Floor( clock );
		var lane = MathF.Sin( drop * 2.399963f + MathF.Floor( clock ) * 1.17f ) * 2.5f;
		var point = Point( frame, jet, fraction, lane, out var velocity );
		var fade = MathF.Min( 1f, MathF.Min( fraction * 12f, (1f - fraction) * 10f ) );
		particle.Position = frame.World.PointToWorld( point );
		particle.Velocity = frame.World.Rotation * velocity;
		particle.Size = new Vector3( .14f, MathF.Max( .35f, velocity.Length * .012f ), 1f );
		particle.Color = new Color( .61f, .70f, .69f );
		particle.Alpha = .48f * MathF.Max( 0f, fade );
	}
}
