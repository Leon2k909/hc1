namespace Facepunch;

/// <summary>
/// Sliding. Press Duck while sprinting on the ground and you drop onto a hip and slide on, faster than the sprint, holding
/// most of that speed for the first half of the slide and then slowing until you come up in a crouch (or standing, if
/// Duck isn't held). A tap is enough: letting go of Duck doesn't stop it. Press Duck again to cancel it and stand straight
/// back into the sprint. Jump ends it in a jump that keeps the speed, Prone ends it on the floor. Duck pressed in the air
/// with running momentum slides as you land, including Jump and Duck pressed together. A late press can use the same
/// landing momentum. Downhill keeps it going and uphill stops it sooner. Only the owner moves the
/// pawn; everyone else sees the third-person hip slide and hears it go down.
/// </summary>
public partial class PlayerPawn
{
	/// <summary>The eye's offset in a slide: lower than a crouch (-16), sat back on one hip.</summary>
	private const float SlideEyeOffset = -24f;

	private const float SlideDropTime = 0.075f;
	private const float SlideRiseTime = 0.1f;

	/// <summary>
	/// How fast a slide bleeds speed (a crouch's is 4). It starts almost free (<see cref="SlideFrictionStart"/>), holds
	/// that for <see cref="SlideHoldTime"/>, then rises to <see cref="SlideFrictionEnd"/> over <see cref="SlideFrictionRamp"/>.
	/// A rifle's 285 u/s sprint slides off at 400 and is still at ~370 half a second in; the slide lasts ~1.15 s and goes
	/// ~375 units (9.5 m).
	/// </summary>
	private const float SlideFrictionStart = 0.12f;
	private const float SlideFrictionEnd = 1.6f;
	private const float SlideHoldTime = 0.35f;
	private const float SlideFrictionRamp = 0.7f;

	/// <summary>How much the keys steer a slide: barely.</summary>
	private const float SlideAcceleration = 1.5f;

	/// <summary>The push the drop gives on top of the sprint's speed, at least to <see cref="SlideStartFloor"/> and at most <see cref="SlideMaxSpeed"/>.</summary>
	private const float SlideBoost = 115f;
	private const float SlideStartFloor = 340f;
	private const float SlideMaxSpeed = 430f;

	/// <summary>Slower than this over the ground and Duck only crouches.</summary>
	private const float SlideMinStartSpeed = 180f;

	/// <summary>The slide ends below this speed: about where a sprint picks up again.</summary>
	private const float SlideEndSpeed = 180f;

	/// <summary>The longest a slide lasts, even downhill.</summary>
	private const float SlideMaxTime = 1.5f;

	/// <summary>How long after a slide ends before another can start.</summary>
	private const float SlideCooldown = 0.15f;
	private const float SlideLatePress = 0.22f;
	private const float SlideLandingGrace = 0.3f;
	private const float SlideAirGrace = 0.15f;

	/// <summary>How soon into a slide a second Duck press cancels it (so the press that started it doesn't).</summary>
	private const float SlideCancelDelay = 0.15f;

	/// <summary>How long after a slide a toggled sprint waits to pick up again (you're getting up, or still crouched).</summary>
	private const float SlideSprintResumeWindow = 0.5f;

	/// <summary>The share of the slope's pull a slide gets: downhill keeps it going, uphill stops it sooner.</summary>
	private const float SlideSlopeHelp = 0.5f;

	/// <summary>Down on one hip, sliding. Holds crouched movement, silences footsteps and drives the third-person pose.</summary>
	[Sync] public bool IsSliding { get; private set; }

	/// <summary>0 to 1, eased in and out with <see cref="IsSliding"/> on every machine: the viewmodel and third-person pose follow it.</summary>
	public float SlideBlend { get; private set; }

	private TimeSince _slideTime;
	private TimeUntil _slideCooldown;

	/// <summary>
	/// Duck tapped or held during a moving jump: slide on landing, even if crouching or releasing Run ended the sprint.
	/// Jump and Duck on the same tick queue this too. Further airborne presses keep the request instead of cancelling it.
	/// </summary>
	private bool _slideOnLanding;
	private bool _landingSlideToggleSprint;
	private bool _slideAirborne;
	private TimeSince _slideAirTime;
	private TimeSince _slideSinceLanding = 100f;
	private Vector3 _slideLandingVelocity;
	private bool _slideEyeActive;
	private float _slideEyeVelocity;

	/// <summary>A cancelled slide's Duck press: it doesn't crouch until Duck is let go.</summary>
	private bool _slideCancelHeld;

	/// <summary>A toggled sprint the slide stopped, to pick up again when it ends (see <see cref="GetWantsToSprint"/>).</summary>
	private bool _resumeSprintAfterSlide;
	private TimeSince _slideEnded;

	/// <summary>The slide's friction now: almost none at first, rising once it's under way.</summary>
	private float SlideFriction
	{
		get
		{
			var t = ((_slideTime - SlideHoldTime) / SlideFrictionRamp).Clamp( 0f, 1f );
			t = t * t * (3f - 2f * t);
			return SlideFrictionStart + (SlideFrictionEnd - SlideFrictionStart) * t;
		}
	}

	private void UpdateSlideBlend()
	{
		// Quick into the hip, a little slower back up.
		var target = IsSliding ? 1f : 0f;
		SlideBlend = SlideBlend.LerpTo( target, 1f - MathF.Exp( -Time.Delta * (IsSliding ? 16f : 7f) ) );
		if ( MathF.Abs( SlideBlend - target ) < 0.002f ) SlideBlend = target;
	}

	// The eye and controller share one height. Use the same headroom-limited target as other stances.
	private void UpdateStanceHeight()
	{
		var target = _eyeHeightOffset;
		var rising = target > _smoothEyeHeight;
		if ( IsSliding ) _slideEyeActive = true;
		if ( !_slideEyeActive || IsProne || IsMantling || IsPipeClimbing || HealthComponent.State != LifeState.Alive )
		{
			_slideEyeActive = false;
			_slideEyeVelocity = 0f;
			_smoothEyeHeight = _smoothEyeHeight.LerpTo( target, Time.Delta * StanceChangeRate( rising ) );
			return;
		}

		// Exact critically damped spring. Cancel residual motion on a reversal or blocked rise.
		var delta = _smoothEyeHeight - target;
		if ( _slideEyeVelocity * delta >= 0f ) _slideEyeVelocity = 0f;
		var omega = 2f / (rising ? SlideRiseTime : SlideDropTime);
		var decay = MathF.Exp( -omega * Time.Delta );
		var step = (_slideEyeVelocity + omega * delta) * Time.Delta;
		_slideEyeVelocity = (_slideEyeVelocity - omega * step) * decay;
		_smoothEyeHeight = target + (delta + step) * decay;
		if ( delta * (_smoothEyeHeight - target) <= 0f || MathF.Abs( target - _smoothEyeHeight ) < .01f )
		{
			_smoothEyeHeight = target;
			_slideEyeVelocity = 0f;
			// A blocked rise can pause between stances. Finish only at the requested stance.
			_slideEyeActive = IsSliding || target != GetEyeHeightOffset();
		}
	}

	/// <summary>
	/// Start a slide on a Duck press while sprinting, or keep one going until it's slowed down, timed out, fallen off a ledge,
	/// or been cancelled, jumped or dropped out of. Runs from <see cref="BuildInput"/>, before the crouch is read.
	/// </summary>
	private void UpdateSlide( bool wasSprinting )
	{
		var cc = CharacterController;
		TrackSlideContact();

		if ( _slideCancelHeld && !Input.Down( "Duck" ) )
			_slideCancelHeld = false;

		if ( !IsSliding )
		{
			if ( CanSlide( ignoreInput: false ) is not null )
			{
				ClearLandingSlide();
				return;
			}

			var sprinting = wasSprinting || IsSprinting;
			var jumping = !cc.IsOnGround || Input.Pressed( "Jump" );
			var airDuck = jumping && Input.Down( "Duck" ) && !_slideCancelHeld
				&& (sprinting || cc.Velocity.WithZ( 0f ).Length >= SlideMinStartSpeed);
			var lateDuck = !jumping && Input.Pressed( "Duck" ) && _slideSinceLanding <= SlideLatePress
				&& _slideLandingVelocity.Length >= SlideMinStartSpeed;
			if ( airDuck || lateDuck )
			{
				// The sprint flag can disappear in the air while its momentum remains. Keep the press for this landing.
				if ( !_slideOnLanding ) _landingSlideToggleSprint = WantsToggleSprint;
				_slideOnLanding = true;
			}

			if ( _slideOnLanding ) TrySlideOnLanding();
			else if ( Input.Pressed( "Duck" ) && sprinting && !jumping ) TryStartSlide();
			return;
		}

		// Jump takes priority over cancelling with Duck. A tap on both can jump out of this slide into the next one.
		if ( Input.Pressed( "Jump" ) )
		{
			var resumeSprint = _resumeSprintAfterSlide;
			StopSlide();
			if ( Input.Down( "Duck" ) && CanSlide( ignoreInput: false ) is null )
			{
				_slideOnLanding = true;
				_landingSlideToggleSprint = resumeSprint;
			}
			return;
		}

		// A second Duck press stands you up out of it, back into the sprint.
		if ( Input.Pressed( "Duck" ) && _slideTime > SlideCancelDelay )
		{
			_slideCancelHeld = true;
			StopSlide();
			return;
		}

		if ( CanSlide( ignoreInput: true ) is not null || (_slideAirborne && _slideAirTime >= SlideAirGrace)
			|| cc.Velocity.WithZ( 0 ).Length < SlideEndSpeed || _slideTime > SlideMaxTime )
			StopSlide();
	}

	// Called either side of movement so the contact tick is recorded even if Duck comes later.
	private void TrackSlideContact()
	{
		var cc = CharacterController;
		if ( !cc.IsOnGround )
		{
			if ( !_slideAirborne ) _slideAirTime = 0f;
			_slideAirborne = true;
			_slideLandingVelocity = cc.Velocity.WithZ( 0f );
		}
		else if ( _slideAirborne )
		{
			_slideAirborne = false;
			_slideSinceLanding = 0f;
			var flat = cc.Velocity.WithZ( 0f );
			// A wall can remove or redirect momentum on impact. Keep only the component still travelling.
			_slideLandingVelocity = flat.Normal * MathF.Max( flat.Length, _slideLandingVelocity.Dot( flat.Normal ) );
		}
		else if ( _slideSinceLanding <= SlideLandingGrace && cc.Velocity.WithZ( 0f ).IsNearZeroLength )
		{
			_slideLandingVelocity = Vector3.Zero;
		}
	}

	private float SlideEntrySpeed( Vector3 flat )
	{
		// Don't revive a stopped slide or redirect saved speed after turning around.
		if ( !_slideOnLanding || _slideSinceLanding > SlideLandingGrace || flat.IsNearZeroLength ) return flat.Length;
		return MathF.Max( flat.Length, _slideLandingVelocity.Dot( flat.Normal ) );
	}

	/// <summary>Consume the request at ground contact, before the next tick can apply crouch friction.</summary>
	private void TrySlideOnLanding()
	{
		if ( !_slideOnLanding ) return;
		if ( CanSlide( ignoreInput: false ) is not null )
		{
			ClearLandingSlide();
			return;
		}

		var cc = CharacterController;
		// BuildInput has not applied a Jump press yet: let that jump leave the ground first.
		if ( !cc.IsOnGround || Input.Pressed( "Jump" ) ) return;
		if ( _slideSinceLanding > SlideLandingGrace || SlideEntrySpeed( cc.Velocity.WithZ( 0f ) ) < SlideMinStartSpeed )
		{
			ClearLandingSlide();
			return;
		}

		// A short hop can land during the previous slide's cooldown. Keep the request until it clears.
		TryStartSlide();
	}

	private void ClearLandingSlide()
	{
		_slideOnLanding = false;
		_landingSlideToggleSprint = false;
		_slideLandingVelocity = Vector3.Zero;
		_slideAirborne = false;
		_slideSinceLanding = 100f;
	}

	internal bool TryStartSlide( bool ignoreInput = false, bool log = false )
	{
		var reason = CanSlide( ignoreInput );
		if ( reason is null && IsSliding ) reason = "already sliding";

		var cc = CharacterController;
		var flat = cc.IsValid() ? cc.Velocity.WithZ( 0 ) : Vector3.Zero;
		if ( reason is null && !cc.IsOnGround ) reason = "in the air";
		var entrySpeed = SlideEntrySpeed( flat );
		if ( reason is null && entrySpeed < SlideMinStartSpeed ) reason = $"too slow ({entrySpeed:F0} u/s)";
		if ( reason is null && !ignoreInput && _slideCooldown.Relative > 0f ) reason = "cooling down";

		if ( reason is not null )
		{
			if ( log ) Log.Info( $"Slide: {reason}" );
			return false;
		}

		var speed = MathF.Min( MathF.Max( entrySpeed + SlideBoost, SlideStartFloor ), SlideMaxSpeed );
		cc.Velocity = flat.Normal * speed;
		if ( log ) Log.Info( $"Slide: from {flat.Length:F0} to {speed:F0} u/s" );

		IsSliding = true;
		IsCrouching = true;
		_slideTime = 0;
		_slideCancelHeld = false;

		// Out of the sprint: the gun comes up as it does when a sprint stops. A toggled sprint picks up again afterwards.
		_resumeSprintAfterSlide = WantsToggleSprint || _landingSlideToggleSprint;
		ClearLandingSlide();
		WantsToggleSprint = false;
		if ( IsSprinting )
		{
			IsSprinting = false;
			OnSprintChanged( true, false );
		}

		PlaySlideSound( WorldPosition );
		return true;
	}

	private string CanSlide( bool ignoreInput )
	{
		if ( HealthComponent.State != LifeState.Alive ) return "dead";
		if ( IsProne || IsFallKnockedDown ) return "lying down";
		if ( IsMantling || IsPipeClimbing ) return "climbing";
		if ( IsNoclipping || IsFrozen || _isTouchingLadder || IsPilotingDrone ) return "can't move";
		if ( HasEquipmentTag( "planting" ) ) return "planting";
		if ( ZombiesPlayerState.For( this ) is { IsDowned: true } ) return "downed";
		if ( !ignoreInput && IsSlowWalking ) return "walking";
		return null;
	}

	private void StopSlide()
	{
		ClearLandingSlide();
		if ( !IsSliding ) return;
		IsSliding = false;
		_slideCooldown = SlideCooldown;
		_slideEnded = 0;
	}

	/// <summary>
	/// For a toggled sprint: whether to pick up the sprint a slide stopped, now that it's ended and you can sprint again.
	/// Run pressed during the slide asks for it too (or takes it back). Gives up once the window's gone (you stayed
	/// crouched).
	/// </summary>
	private bool ResumeSprintAfterSlide()
	{
		if ( IsSliding )
		{
			if ( Input.Pressed( "Run" ) ) _resumeSprintAfterSlide = !_resumeSprintAfterSlide;
			return false;
		}

		if ( !_resumeSprintAfterSlide ) return false;
		if ( _slideEnded > SlideSprintResumeWindow )
		{
			_resumeSprintAfterSlide = false;
			return false;
		}
		if ( !CanSprint ) return false;

		_resumeSprintAfterSlide = false;
		return true;
	}

	/// <summary>
	/// The slope's pull along the ground: walking, the legs hold you against it, but a slide only has friction. Called on
	/// the ground, before friction.
	/// </summary>
	private void ApplySlideSlope()
	{
		var tr = Scene.Trace.Ray( WorldPosition + Vector3.Up * 4f, WorldPosition + Vector3.Down * 8f )
			.IgnoreGameObjectHierarchy( GameObject )
			.WithoutTags( "corpse", "ragdoll", "player" )
			.Run();

		if ( !tr.Hit ) return;

		var n = tr.Normal;
		if ( n.z >= 0.999f || n.z <= 0f ) return;

		// Gravity's part along the plane, horizontally: g n.z (n.x, n.y), pointing downhill.
		CharacterController.Velocity += Global.Gravity.z * n.z * n.WithZ( 0 ) * SlideSlopeHelp * Time.Delta;
	}

	/// <summary>Dropping onto the ground at a run: the landing for whatever it's made of, a little softer.</summary>
	[Rpc.Broadcast]
	private void PlaySlideSound( Vector3 position )
	{
		var tr = Scene.Trace.Ray( position + Vector3.Up * 8f, position + Vector3.Down * 16f )
			.IgnoreGameObjectHierarchy( GameObject )
			.WithoutTags( "corpse", "ragdoll" )
			.Run();

		var sound = (tr.Hit ? WorldSounds.Landing( WorldSounds.SurfaceAt( tr ) ) : null) ?? LandSound;
		if ( sound is null ) return;

		var snd = Sound.Play( sound, tr.Hit ? tr.HitPosition : position );
		if ( !snd.IsValid() ) return;

		snd.Volume *= 0.7f;
		snd.SpacialBlend = IsViewer ? 0 : snd.SpacialBlend;
	}
}
