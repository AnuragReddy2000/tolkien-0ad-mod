/**
 * EyeOfSauron — Barad-dûr's map-wide gaze (Mordor).
 *
 * A single short-lived, non-interactive seer reveals the map through its
 * vision range. It stays at Barad-dûr for the duration of the search.
 *
 * Cycle: cooldown -> auto-cast with a global warning -> map reveal -> cooldown.
 * The ability lives and dies with Barad-dûr:
 * capture or destruction ends it. Requires a completed wonder (gated on
 * the Foundation component) owned by a Mordor-civ player.
 *
 * Verified engine APIs used: Timer.SetInterval/GetTime (cf. Visibility.js),
 * Position.JumpTo (cf. Health.js), Ownership.SetOwner, Engine.AddEntity /
 * Engine.DestroyEntity (cf. Health.js), GuiInterface.AddTimeNotification
 * (cf. CeasefireManager.js).
 */
function EyeOfSauron() {}

EyeOfSauron.prototype.Schema =
	"<optional>" +
		"<element name='Cooldown' a:help='Ms between searches (default 480000 = ~8 min).'>" +
			"<data type='nonNegativeInteger'/>" +
		"</element>" +
	"</optional>" +
	"<optional>" +
		"<element name='SearchDuration' a:help='Ms the map stays revealed (default 40000).'>" +
			"<data type='nonNegativeInteger'/>" +
		"</element>" +
	"</optional>" +
	"<optional>" +
		"<element name='SeerTemplate' a:help='Seer entity template (default units/mordor/eye_seer).'>" +
			"<text/>" +
		"</element>" +
	"</optional>";

EyeOfSauron.prototype.Init = function()
{
	this.cooldown = this.template.Cooldown ? +this.template.Cooldown : 480000;
	this.searchDuration = this.template.SearchDuration ? +this.template.SearchDuration : 40000;
	this.seerTemplate = "units/mordor/eye_seer";
	if (this.template.SeerTemplate)
		this.seerTemplate = typeof this.template.SeerTemplate == "string" ?
			this.template.SeerTemplate :
			this.template.SeerTemplate._string || this.seerTemplate;

	this.phase = "cooldown";
	this.nextCastTime = 0;
	this.searchEndsAt = 0;
	this.seer = INVALID_ENTITY;
	this.firstTickDone = false;

	const cmpTimer = Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer);
	cmpTimer.SetInterval(this.entity, IID_EyeOfSauron, "EyeTick", 1000, 1000);
};

/**
 * The Eye only serves its builder: a completed wonder held by Mordor.
 * Foundations (under construction), captured or gaia-held towers stay dark.
 */
EyeOfSauron.prototype.IsEmpowered = function()
{
	if (Engine.QueryInterface(this.entity, IID_Foundation))
		return false;

	const cmpOwnership = Engine.QueryInterface(this.entity, IID_Ownership);
	if (!cmpOwnership)
		return false;
	const owner = cmpOwnership.GetOwner();
	if (owner == INVALID_PLAYER || owner == 0)
		return false;

	const cmpPlayerManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_PlayerManager);
	const cmpPlayer = Engine.QueryInterface(cmpPlayerManager.GetPlayerByID(owner), IID_Player);
	if (!cmpPlayer)
		return false;
	// Player entities carry their civ on Identity (cf. Player.js template
	// expansion); there is no Player.GetCiv.
	const cmpOwnerIdentity = Engine.QueryInterface(cmpPlayerManager.GetPlayerByID(owner), IID_Identity);
	if (!cmpOwnerIdentity || cmpOwnerIdentity.GetCiv() != "mordor")
		return false;
	if (cmpPlayer.IsDefeated && cmpPlayer.IsDefeated())
		return false;

	return true;
};

EyeOfSauron.prototype.GetOwner = function()
{
	return Engine.QueryInterface(this.entity, IID_Ownership).GetOwner();
};

EyeOfSauron.prototype.DestroySeer = function()
{
	if (this.seer == INVALID_ENTITY)
		return;
	// The seer may already have been removed during cleanup.
	if (Engine.QueryInterface(this.seer, IID_Position))
		Engine.DestroyEntity(this.seer);
	this.seer = INVALID_ENTITY;
};

EyeOfSauron.prototype.WarnAll = function(message, duration)
{
	const cmpGuiInterface = Engine.QueryInterface(SYSTEM_ENTITY, IID_GuiInterface);
	if (!cmpGuiInterface)
		return;
	cmpGuiInterface.AddTimeNotification({
		"message": message,
		"translateMessage": true
	}, duration || 8000);
};

EyeOfSauron.prototype.TryCast = function(owner, now)
{
	this.seer = Engine.AddEntity(this.seerTemplate);
	if (this.seer == INVALID_ENTITY)
	{
		this.nextCastTime = now + 30000;
		return;
	}
	const cmpSeerOwnership = Engine.QueryInterface(this.seer, IID_Ownership);
	if (cmpSeerOwnership)
		cmpSeerOwnership.SetOwner(owner);
	const cmpSeerPosition = Engine.QueryInterface(this.seer, IID_Position);
	if (!cmpSeerPosition)
	{
		this.DestroySeer();
		this.nextCastTime = now + 30000;
		return;
	}
	const cmpOwnPosition = Engine.QueryInterface(this.entity, IID_Position);
	if (!cmpOwnPosition || !cmpOwnPosition.IsInWorld())
	{
		this.DestroySeer();
		this.nextCastTime = now + 30000;
		return;
	}
	const home = cmpOwnPosition.GetPosition2D();
	cmpSeerPosition.JumpTo(home.x, home.y);

	this.searchEndsAt = now + this.searchDuration;
	this.phase = "search";

	this.WarnAll("The Eye of Sauron Opens — no shadow escapes the Gaze.", 8000);
};

EyeOfSauron.prototype.EndSearch = function(message)
{
	this.DestroySeer();
	this.phase = "cooldown";
	this.nextCastTime = Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer).GetTime() + this.cooldown;
	if (message)
		this.WarnAll(message, 6000);
};

EyeOfSauron.prototype.EyeTick = function()
{
	if (!this.IsEmpowered())
	{
		// Captured, unfinished, or ownerless: no gaze, and no lingering seer.
		if (this.phase == "search")
			this.EndSearch("");
		else
			this.DestroySeer();
		return;
	}

	const now = Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer).GetTime();

	if (!this.firstTickDone)
	{
		// Grace period after completion before the first gaze.
		this.firstTickDone = true;
		this.nextCastTime = now + 30000;
	}

	if (this.phase == "cooldown")
	{
		if (now >= this.nextCastTime)
			this.TryCast(this.GetOwner(), now);
		return;
	}

	// The seer is invisible and non-interactive, but still clean up if removed.
	if (this.seer == INVALID_ENTITY || !Engine.QueryInterface(this.seer, IID_Position))
	{
		this.EndSearch("");
		return;
	}
	if (now >= this.searchEndsAt)
		this.EndSearch("The Eye Turns Elsewhere.");
};

EyeOfSauron.prototype.OnDestroy = function()
{
	this.DestroySeer();
};

Engine.RegisterComponentType(IID_EyeOfSauron, "EyeOfSauron", EyeOfSauron);
