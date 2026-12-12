namespace Facepunch;

public sealed class OperationsSlidingDoors : Component
{
	[Property] public GameObject LeftOuter { get; set; }
	[Property] public GameObject LeftInner { get; set; }
	[Property] public GameObject RightOuter { get; set; }
	[Property] public GameObject RightInner { get; set; }

	[Sync( SyncFlags.FromHost )] public float OpenFraction { get; set; }

	protected override void OnStart()
	{
		// The route refresh must ignore the four moving colliders, even when shut.
		if ( LeftOuter.IsValid() ) LeftOuter.Tags.Add( "door" );
		if ( LeftInner.IsValid() ) LeftInner.Tags.Add( "door" );
		if ( RightOuter.IsValid() ) RightOuter.Tags.Add( "door" );
		if ( RightInner.IsValid() ) RightInner.Tags.Add( "door" );
		Scene.NavMesh.ExcludedBodies.Add( "door" );
	}

	private bool InApproach( Vector3 position )
	{
		var offset = position - WorldPosition;
		return MathF.Abs( offset.x ) < 150 && MathF.Abs( offset.y ) < 92
			&& offset.z > -24 && offset.z < 96;
	}

	private bool HasNearbyActor()
	{
		var actors = Scene.GetSystem<BotSystem>();
		foreach ( var pawn in actors?.AlivePawns ?? Scene.GetAllComponents<PlayerPawn>() )
		{
			if ( pawn.IsValid() && pawn.HealthComponent is { State: LifeState.Alive } && InApproach( pawn.WorldPosition ) )
				return true;
		}

		foreach ( var bot in actors?.AliveBots ?? Scene.GetAllComponents<LightweightCombatBot>() )
		{
			if ( bot.IsValid() && bot.IsAlive && InApproach( bot.WorldPosition ) )
				return true;
		}

		return false;
	}

	protected override void OnFixedUpdate()
	{
		if ( Networking.IsHost )
		{
			var occupied = HasNearbyActor();
			var step = Time.Delta / 0.55f;
			OpenFraction = occupied ? Math.Min( 1f, OpenFraction + step ) : Math.Max( 0f, OpenFraction - step );
		}

		var travel = OpenFraction * OpenFraction * (3f - 2f * OpenFraction);
		Move( LeftOuter, -45f - 15f * travel );
		Move( LeftInner, -15f - 45f * travel );
		Move( RightOuter, 45f + 15f * travel );
		Move( RightInner, 15f + 45f * travel );
	}

	private static void Move( GameObject panel, float position )
	{
		if ( panel.IsValid() )
			panel.LocalPosition = panel.LocalPosition.WithY( position );
	}
}
